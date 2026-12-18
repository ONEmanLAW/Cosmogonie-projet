from main import count_fingers

# main ouverte, doigts vers le haut (y diminue vers le haut de l'image)
open_hand = [(0.5, 0.9)] * 21
for base_x, joints in [(0.30, [1, 2, 3, 4]), (0.42, [5, 6, 7, 8]), (0.50, [9, 10, 11, 12]),
                       (0.58, [13, 14, 15, 16]), (0.66, [17, 18, 19, 20])]:
    for k, j in enumerate(joints):
        open_hand[j] = (base_x - (0.05 * k if j <= 4 else 0), 0.7 - 0.1 * k)
assert count_fingers(open_hand) == 5, count_fingers(open_hand)

# poing : tous les bouts repliés vers le poignet / la paume
fist = list(open_hand)
for tip, pip in zip([8, 12, 16, 20], [6, 10, 14, 18]):
    fist[tip] = (fist[pip][0], 0.75)
fist[4] = (0.55, 0.7)  # pouce replié sur la paume, près de l'auriculaire
assert count_fingers(fist) == 0, count_fingers(fist)
print("ok")

# paquets rover : mêmes octets que la page web (réveil, seq 0) + échappement de 0x8D
import rover
rover._seq = 0
assert rover.packet(0x11, 0x13, 0x0D).hex(" ") == "8d 3a 11 01 13 0d 00 93 d8", rover.packet(0x11, 0x13, 0x0D).hex(" ")
assert "ab 05" in rover.packet(0x12, 0x16, 0x01, [0x8D]).hex(" ")
# virage d'un angle précis : cap sur 2 octets (poids fort d'abord), -45° (gauche) = cap 315
rover._seq = 0
assert rover.drive_with_heading(0, 315).hex(" ") == "8d 3a 12 01 16 07 00 00 01 3b 00 59 d8", rover.drive_with_heading(0, 315).hex(" ")
r = rover.Rover.__new__(rover.Rover)  # sans Bluetooth
r.tourner(-45)
assert (r.move, r.cap, r.nouveau_virage) == (rover.ROTATION, 315, True), (r.move, r.cap)
r.tourner(90)
assert r.cap == 90
print("ok rover")

# volant : mains à plat = tout droit, main droite plus basse = virage à droite (roue gauche plus rapide)
from main import steer
_, flat = steer((0.3, 0.5), (0.7, 0.5))
assert flat == (1, 120, 1, 120), flat
_, right = steer((0.3, 0.4), (0.7, 0.6))
assert right[1] > right[3], right
_, left = steer((0.3, 0.6), (0.7, 0.4))
assert left[1] < left[3], left
_, hard = steer((0.5, 0.0), (0.5001, 1.0))  # volant tourné à fond : pas de vitesse hors 0-255
assert 0 <= hard[1] <= 255 and 0 <= hard[3] <= 255, hard
print("ok volant")
