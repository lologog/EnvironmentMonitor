from machine import Pin, I2C
from time import sleep_ms
from lcd import LCD
import dht

# DHT11 configuration
DHT11_MEAS_PIN = 22

# LCD configuration
I2C_ID = 0
SDA_PIN = 0
SCL_PIN = 1
I2C_FREQ = 100000
LCD_ADDRESS = 0x27

# DHT11 API
def init_dht11_sensor():
    return dht.DHT11(Pin(DHT11_MEAS_PIN))

def read_dht11_sensor(sensor):
    sensor.measure()

    temperature = sensor.temperature()
    humidity = sensor.humidity()

    return temperature, humidity

# LCD API
def init_lcd():
    i2c = I2C(I2C_ID, sda=Pin(SDA_PIN), scl=Pin(SCL_PIN), freq=I2C_FREQ)

    devices = i2c.scan()

    if LCD_ADDRESS not in devices:
        raise OSError("LCD not found")

    return LCD(i2c, LCD_ADDRESS)

def write_env_to_lcd(lcd, temperature, humidity):
    lcd.clear()

    lcd.move_to(0, 0)
    lcd.write(f"Temp: {temperature} C")

    lcd.move_to(0, 1)
    lcd.write(f"Wilg: {humidity} %")

# Pin setup
led = Pin("LED", Pin.OUT)

# Main application
def main():
    sensor = init_dht11_sensor()
    lcd = init_lcd()

    while True:
        led.toggle()

        temperature, humidity = read_dht11_sensor(sensor)

        print(f"Temperature: {temperature} C")
        print(f"Humidity: {humidity} %")

        write_env_to_lcd(lcd, temperature, humidity)

        sleep_ms(2000)

main()