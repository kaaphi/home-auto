class NoSuchDeviceException(Exception):
    def __init__(self, name: str) -> None:
        super().__init__(f"Device {name} does not exist!")