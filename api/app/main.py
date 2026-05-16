import logging
import os
from contextlib import asynccontextmanager
from typing import Annotated

from fastapi import FastAPI, Depends, HTTPException, Response, status

from app.schemas.api_models import DeviceView, DeviceState, DeviceGroupView, HouseDevicesView
from app.schemas.config import load_config
from app.services import NoSuchDeviceException
from app.services.house_devices import HouseDevicesService
from app.services.kasa_devices import KasaDevices

logging.basicConfig(level=logging.INFO)

logger = logging.getLogger(__name__)

@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Application startup: Initializing devices...")
    config = load_config(os.getenv("HOME_AUTO_CONFIG", "config.toml"))
    devices = KasaDevices.load(config)
    app.state.house_devices_service = HouseDevicesService(config, devices)
    yield
    logger.info("Application shutdown: Shutting down devices...")
    await devices.disconnect()

app: FastAPI = FastAPI(lifespan=lifespan)

def get_devices_service() -> HouseDevicesService:
    return app.state.house_devices_service

DevicesServiceDep = Annotated[HouseDevicesService, Depends(get_devices_service)]

@app.get("/devices")
async def get_devices(devices_service: DevicesServiceDep) -> HouseDevicesView:
    return await devices_service.get_house_devices()

@app.get("/devices/{name}/state")
async def get_device_state(devices_service: DevicesServiceDep, name: str) -> DeviceState:
    state = devices_service.get_device_state(name)
    if not state:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Device not found")
    return state

@app.put("/devices/{name}/state")
async def set_device_state(devices_service: DevicesServiceDep, name: str, state: DeviceState) -> Response:
    try:
        await devices_service.set_device_state(name, state)
    except NoSuchDeviceException:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"Device {name} not found")

    return Response(status_code=status.HTTP_200_OK)

