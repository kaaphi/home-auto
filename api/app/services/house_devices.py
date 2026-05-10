import logging

from app.schemas.api_models import HouseDevicesView, DeviceGroupView, DeviceView, DeviceState
from app.schemas.config import Config
from app.services import NoSuchDeviceException
from app.services.kasa_devices import KasaDevices

logger = logging.getLogger(__name__)

class HouseDevicesService:
    def __init__(self, config: Config, devices: KasaDevices) -> None:
        self.config = config
        self.devices = devices

    async def get_house_devices(self) -> HouseDevicesView:
        await self.devices.refresh_devices()
        group_list: list[DeviceGroupView] = []
        default_group = DeviceGroupView(name="Default", is_default=True)
        named_groups = {}
        for device in self.devices.get_devices():
            group_name = device.config.group
            if not group_name:
                group = default_group
            else:
                group = named_groups.setdefault(group_name, DeviceGroupView(name=group_name))

            group.devices.append(DeviceView.from_controlled_device(device))

        if len(default_group.devices) > 0:
            group_list.append(default_group)

        for group in named_groups.values():
            group_list.append(group)

        return HouseDevicesView(house_name=self.config.house_name, device_groups=group_list)

    def get_device_state(self, name: str) -> DeviceState|None:
        device = self.devices.get_device(name)
        return DeviceState.from_controlled_device(device).state if device else None

    async def set_device_state(self, name: str, state: DeviceState) -> None:
        logger.info(f"Setting device {name} to {state}")
        device = self.devices.get_device(name)
        if not device:
            raise NoSuchDeviceException(name)

        await device.device.set_state(state.is_on)
        await device.device.update()