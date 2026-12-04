from machine import Pin, I2C
from time import sleep_ms
from lcd import LCD
import dht

# DHT11 configuration
DHT11_MEAS_PIN = 22
DHT11_MEAS_INTERVAL = 2000 # [ms]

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

def display_measurements(lcd, temperature, humidity):
    lcd.clear()
    lcd.move_to(0, 0)
    lcd.write(f"Temp: {temperature} C")
    lcd.move_to(0, 1)
    lcd.write(f"Wilg: {humidity} %")

def display_error(lcd):
    lcd.clear()
    lcd.write("Blad DHT11")

# Pin setup
led = Pin("LED", Pin.OUT)

# Main application
def main():
    sensor = init_dht11_sensor()
    lcd = init_lcd()

    previous = None

    while True:
        led.toggle()

        try:
            temperature, humidity = read_dht11_sensor(sensor)

        except OSError:
            print("DHT11 error")

            # Display error message only when the LCD state changes
            if previous != "ERROR":
                display_error(lcd)
                previous = "ERROR"

        else:
            print(f"Temperature: {temperature} C")
            print(f"Humidity: {humidity} %")

            # Update LCD only when measurements change
            if previous != (temperature, humidity):
                display_measurements(lcd, temperature, humidity)
                previous = (temperature, humidity)

        sleep_ms(DHT11_MEAS_INTERVAL)

if __name__ == "__main__":
    main()