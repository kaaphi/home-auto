from typing import Type

from pydantic import BaseModel, SerializeAsAny

from app.services.kasa_devices import ControlledDevice

class DeviceView(BaseModel):
    name: str
    alias: str
    state: DeviceState

    @staticmethod
    def from_controlled_device(controlled_device: ControlledDevice):
        return DeviceView(
            name=controlled_device.config.name,
            alias=controlled_device.device.alias,
            state=DeviceState(is_on=controlled_device.device.is_on)
        )

class DeviceState(BaseModel):
    is_on: bool
