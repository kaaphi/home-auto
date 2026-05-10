import logging
from contextlib import asynccontextmanager
from typing import Annotated

from fastapi import FastAPI, Depends, HTTPException, Response, status

from app.schemas.api_models import DeviceView, DeviceState
from app.schemas.config import load_config
from app.services.kasa_devices import KasaDevices

logging.basicConfig(level=logging.INFO)

logger = logging.getLogger(__name__)

@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Application startup: Initializing devices...")
    config = load_config("local_config.toml")
    app.state.devices = await KasaDevices.load(config)
    yield
    logger.info("Application shutdown: Shutting down devices...")
    await app.state.devices.disconnect()

app: FastAPI = FastAPI(lifespan=lifespan)

def get_state_devices() -> KasaDevices:
    return app.state.devices

DevicesDep = Annotated[KasaDevices, Depends(get_state_devices)]

@app.get("/devices")
def get_devices(devices: DevicesDep) -> list[DeviceView]:
    return [DeviceView.from_controlled_device(d) for d in devices.get_devices()]

@app.get("/devices/{name}/state")
async def get_device_state(devices: DevicesDep, name: str) -> DeviceState:
    device = devices.get_device(name)
    if not device:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Device not found")
    return DeviceView.from_controlled_device(device).state

@app.put("/devices/{name}/state")
async def set_device_state(devices: DevicesDep, name: str, state: DeviceState) -> Response:
    logger.info(f"Setting device {name} to {state}")
    device = devices.get_device(name)
    if not device:
        raise HTTPException(404, "Device not found")

    await device.device.set_state(state.is_on)
    await device.device.update()
    return Response(status_code=status.HTTP_200_OK)

