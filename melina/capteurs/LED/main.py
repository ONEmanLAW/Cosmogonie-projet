from machine import Pin
from neopixel import NeoPixel
from time import sleep_ms, ticks_ms, ticks_diff
from math import sin, exp, pi
from random import randint

PIN_LED = 5
NB_LEDS = 30

# Réglages
OEUF     = (70, 25, 3)     # coquille : orange chaud
POUSSIN  = (150, 90, 5)    # poussin : jaune vif
CENTRE   = 14.5            # position du poussin (milieu de la bande)
TAILLE   = 2.5             # taille du poussin
BATTEMENT = 1500           # durée d'un battement en ms
DUREE_GIGOTE = 900         # durée d'un gigotement en ms

bande = NeoPixel(Pin(PIN_LED, Pin.OUT), NB_LEDS)

def cloche(x, largeur):
    return exp(-(x / largeur) ** 2)

def pulsation(t):
    # Double battement "boum-boum", entre 0 et 1
    p = (t % BATTEMENT) / BATTEMENT
    return cloche(p - 0.20, 0.08) + 0.6 * cloche(p - 0.42, 0.08)

debut = ticks_ms()
prochain = 3000            # moment du prochain gigotement

try:
    while True:
        t = ticks_diff(ticks_ms(), debut)
        pulse = pulsation(t)

        # Balancement lent du poussin
        position = CENTRE + 0.8 * sin(2 * pi * t / 4000)

        # Gigotement de temps en temps
        if t >= prochain:
            g = (t - prochain) / DUREE_GIGOTE
            if g < 1:
                position += 2.5 * sin(pi * g) * sin(8 * pi * g)
            else:
                prochain = t + randint(3000, 6000)

        force_oeuf = 0.2 + 0.8 * pulse
        force_poussin = 0.5 + 0.5 * pulse

        for i in range(NB_LEDS):
            m = cloche(i - position, TAILLE)   # 1 = poussin, 0 = coquille
            bande[i] = tuple(
                int(OEUF[c] * force_oeuf * (1 - m) + POUSSIN[c] * force_poussin * m)
                for c in range(3)
            )

        bande.write()
        sleep_ms(20)
finally:
    bande.fill((0, 0, 0))
    bande.write()