from machine import Pin
import time

bouton = Pin(4, Pin.IN, Pin.PULL_UP)   # fil du haut (marron) : 1 = relâché, 0 = appuyé
led = Pin(5, Pin.OUT, value=0)         # fil de gauche (blanc) via 220 Ω, éteinte au départ

robot_allume = False

print("Prêt : appuie sur le bouton")

while True:
    if not robot_allume and bouton.value() == 0:
        time.sleep_ms(30)              # anti-rebond
        if bouton.value() == 0:
            robot_allume = True
            led.value(1)
            print("Robot allumé, en attente du déverrouillage")

    time.sleep_ms(10)