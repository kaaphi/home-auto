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
        self.devices: list[ControlledDevice] = [ControlledDevice(d, self.cache.get_device_configuration(d.mac)) for d in config.devices if d.enabled]

    def get_device(self, name: str) -> ControlledDevice|None:
        return next((d for d in self.devices if d.config.name == name), None)

    def get_devices(self) -> Iterable[ControlledDevice]:
        return self.devices

    @staticmethod
    async def load(config: Config) -> KasaDevices:
        devices = KasaDevices(config)
        await devices.refresh_devices()
        return devices


    async def disconnect(self):
        await asyncio.gather(
            *[d.device.disconnect() for d in self.devices]
        )

    async def refresh_devices(self):
        results = await asyncio.gather(*[d.refresh() for d in self.devices])

        logger.info(results)

        if not all(results):
            logger.info("At least one device doesn't have a valid cached config, will rediscover devices.")
            await self.rediscover_devices()

    @retry(
        stop=stop_after_attempt(3),
        reraise=True
    )
    async def rediscover_devices(self):
        raw_discovered = await Discover.discover(
            target=self.config.environment.discovery_target,
            credentials=self.config.environment.get_kasa_credentials(),
        )
        discovered = {d.mac:d for _, d in raw_discovered.items()}

        failed_discovery: list[ConfiguredDevice] = []
        wait_for = []
        for d in self.devices:
            if d.device is None:
                found_device = discovered.get(d.config.mac)
                if found_device:
                    wait_for.append(found_device.update())
                    d.device = found_device
                    self.cache.add_device(d)
                else:
                    failed_discovery.append(d.config)

        self.cache.store_cache()

        await asyncio.gather(*wait_for)

        if len(failed_discovery) > 0:
            raise Exception(f"Failed to discover devices: {failed_discovery}!")


class ControlledDevice:
    def __init__(self, configured_device: ConfiguredDevice, kasa_config: Device.Config|None):
        self.config: ConfiguredDevice = configured_device
        self.device: Device|None = None
        self.kasa_config: Device.Config|None = kasa_config

    async def refresh(self) -> bool:
        if not self.device:
            if self.kasa_config:
                try:
                    self.device = await Device.connect(config=self.kasa_config)
                except KasaException:
                    logger.warning(f"Failed to connect to device {self.config}.", exc_info=True)
            else:
                return False

        if self.device:
            try:
                await self.device.update()
                if self.device.mac == self.config.mac:
                    return True
                else:
                    logger.warning(f"Device {self.config} MAC didn't match after update, IP address probably changed.")
            except KasaException:
                logger.warning(f"Failed to update device {self.config}.", exc_info=True)

        self.device = None
        return False

class DeviceCache:
    def __init__(self, cache_file: str):
        self.device_config: dict[str, dict] = {}
        self.cache_file = cache_file
        pass

    def add_device(self, controlled_device: ControlledDevice):
        self.device_config[controlled_device.config.mac] = controlled_device.device.config.to_dict()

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