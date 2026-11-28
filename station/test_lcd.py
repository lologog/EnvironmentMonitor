from machine import Pin, I2C

i2c = I2C(0, sda=Pin(0), scl=Pin(1), freq=100000)

devices = i2c.scan()

for device in devices:
    print(f"I2C address: {hex(device)}")

if not devices:
    print("No I2C devices found")
