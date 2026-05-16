import asyncio
import json
import logging
import os
from typing import Iterable

from kasa import Discover, Device, KasaException, Credentials, UnsupportedDeviceError
from tenacity import retry, stop_after_attempt

from app.schemas.config import ConfiguredDevice, Config

CACHE_FILE_NAME = "kasa_device_cache.json"

logger = logging.getLogger(__name__)

class KasaDevices:
    def __init__(self, config: Config):
        self.config: Config = config
        self.cache: DeviceCache = DeviceCache.load_from_config(config)
        self.devices: list[ControlledDevice] = [ControlledDevice(d, self.cache.get_device_configuration(d.ip_address)) for d in config.devices if d.enabled]

    def get_device(self, name: str) -> ControlledDevice|None:
        return next((d for d in self.devices if d.config.name == name), None)

    def get_devices(self) -> Iterable[ControlledDevice]:
        return self.devices

    @staticmethod
    def load(config: Config) -> KasaDevices:
        devices = KasaDevices(config)
        return devices


    async def disconnect(self):
        await asyncio.gather(
            *[d.disconnect() for d in self.devices]
        )

    async def refresh_devices(self):
        results = await asyncio.gather(*[d.refresh(self.config) for d in self.devices])

        save_cache = False
        for i, discovered in enumerate(results):
            if discovered:
                self.cache.add_device(self.devices[i])
                save_cache = True

        if save_cache:
            self.cache.store_cache()

class ControlledDevice:
    def __init__(self, configured_device: ConfiguredDevice, kasa_config: Device.Config|None):
        self.config: ConfiguredDevice = configured_device
        self.device: Device|None = None
        self.kasa_config: Device.Config|None = kasa_config

    async def refresh(self, config: Config) -> bool:
        """
        :return: True if newly discovered, False otherwise
        """
        discovered_device = False
        if not self.device:
            try:
                if self.kasa_config:
                    logger.info(f"Connecting to device {self.config} from cached configuration.")
                    self.device = await Device.connect(config=self.kasa_config)
                else:
                    logger.info(f"Discovering device {self.config}.")
                    self.device = await Discover.discover_single(host=self.config.ip_address, credentials=config.environment.get_kasa_credentials())
                    self.kasa_config = self.device.config
                    discovered_device = True
            except KasaException:
                logger.warning(f"Failed to connect to device {self.config}.", exc_info=True)

        if self.device:
            try:
                await self.device.update()
            except KasaException:
                logger.warning(f"Failed to update device {self.config}.", exc_info=True)

        return discovered_device

    async def disconnect(self):
        if self.device:
            await self.device.disconnect()

class DeviceCache:
    def __init__(self, cache_file: str):
        self.device_config: dict[str, dict] = {}
        self.cache_file = cache_file
        pass

    def add_device(self, controlled_device: ControlledDevice):
        self.device_config[controlled_device.config.ip_address] = controlled_device.device.config.to_dict()

    def get_device_configuration(self, mac: str) -> Device.Config|None:
        config_dict = self.device_config.get(mac)
        if config_dict:
            return Device.Config.from_dict(config_dict)
        else:
            return None

    def load_cache(self):
        if os.path.exists(self.cache_file):
            with open(self.cache_file, "r") as f:
                self.device_config = json.load(f)
        else:
            self.device_config = {}

    def store_cache(self):
        with open(self.cache_file, "w") as cache_file:
            json.dump(self.device_config, cache_file)

    @staticmethod
    def load_from_config(config: Config) -> DeviceCache:
        cache_file = os.path.join(config.environment.cache_dir, CACHE_FILE_NAME)
        cache = DeviceCache(cache_file)
        cache.load_cache()
        return cache