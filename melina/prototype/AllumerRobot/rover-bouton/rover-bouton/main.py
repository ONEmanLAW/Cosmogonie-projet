# À enregistrer sur l'ESP32 sous le nom main.py
from machine import Pin
import time

bouton = Pin(4, Pin.IN, Pin.PULL_UP)   # fil marron : 1 = relâché, 0 = appuyé
led = Pin(5, Pin.OUT, value=0)         # LED du bouton, éteinte au départ

print("BOUTON_PRET")                   # lu par la page web, ne pas modifier

while True:
    if bouton.value() == 0:
        time.sleep_ms(30)              # anti-rebond
        if bouton.value() == 0:
            led.value(1)
            print("Robot allumé, en attente du déverrouillage")
            print("BOUTON_APPUYE")     # lu par la page web, ne pas modifier
            while bouton.value() == 0: # attend le relâchement
                time.sleep_ms(10)
            time.sleep_ms(30)
    time.sleep_ms(10)
