import smbus2
from time import sleep
import lgpio

bus = smbus2.SMBus(1)
h = lgpio.gpiochip_open(0)
address = 0x20

inta_pin = 16
intb_pin = 26

def main():
    setup()

    while True:
        sleep(0.05)

def setup():
    ## MCP Config
    # Enable pull-ups
    bus.write_byte_data(address, 0x0C, 0xFF)
    bus.write_byte_data(address, 0x0D, 0xFF)

    # interupt on change
    bus.write_byte_data(address, 0x04, 0xFF)
    bus.write_byte_data(address, 0x05, 0xFF)

    # Compare against previous value
    bus.write_byte_data(address, 0x08, 0x00)
    bus.write_byte_data(address, 0x09, 0x00)

    # Reset int pins
    bus.read_byte_data(address, 0x10)
    bus.read_byte_data(address, 0x11)

    ## RPi Interrupt pins
    lgpio.gpio_claim_input(h, inta_pin, lgpio.SET_PULL_UP)
    lgpio.gpio_claim_input(h, intb_pin, lgpio.SET_PULL_UP)
    lgpio.gpio_claim_alert(h, inta_pin, lgpio.FALLING_EDGE)
    lgpio.gpio_claim_alert(h, intb_pin, lgpio.FALLING_EDGE)

    lgpio.gpio_set_debounce_micros(h, inta_pin, 5000)
    lgpio.gpio_set_debounce_micros(h, intb_pin, 5000)
    lgpio.callback(h, inta_pin, lgpio.FALLING_EDGE, handle_interupt)
    lgpio.callback(h, intb_pin, lgpio.FALLING_EDGE, handle_interupt)

def get_pin_val(side: str)->list[int]:
    side = side.lower()
    match side:
        case 'a':
            gpio_addr = 0x12
        case 'b':
            gpio_addr = 0x13
        case _:
            raise Exception(f"Unrecognised side: {side}")

    pin_states = bus.read_byte_data(address, gpio_addr)

    result = []

    for i in range(0,8):
        result.append((pin_states >> i) & 1)

    return result

def handle_interupt(handle, gpio, level, timestamp):
    if gpio == inta_pin:
        side = 'a'
        int_reg = 0x10
    elif gpio == intb_pin:
        side = 'b'
        int_reg = 0x11
    else:
        raise Exception('Unrecognised type')

    bus.read_byte_data(address, int_reg) # Clears intterupt on MCP

    results = get_pin_val(side)
    print(f"{side}: {results}")

main()