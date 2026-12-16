# Lancé tout seul au démarrage, avant main.py :
# il connecte le Wi-Fi. Même fichier dans disque/ et stele/ : si tu changes le Wi-Fi, change les deux.
import network, time

WIFI_NOM = "Cudy-F810"  # le réseau 2,4 GHz du routeur : l'ESP32 ne voit pas « Cudy-F810-5G »
WIFI_MDP = "13022495"

wifi = network.WLAN(network.STA_IF)
wifi.active(True)
wifi.config(txpower=8.5)  # Wi-Fi moins fort = moins de courant d'un coup : sinon l'USB peut se couper au démarrage
while not wifi.isconnected():
    print("Connexion au Wi-Fi", WIFI_NOM, "...")
    wifi.disconnect()  # sinon « Wifi Internal Error » après un soft reboot
    wifi.connect(WIFI_NOM, WIFI_MDP)
    for _ in range(100):  # on attend 20 secondes max
        if wifi.isconnected():
            break
        time.sleep_ms(200)
    else:
        statut = wifi.status()
        if statut == network.STAT_NO_AP_FOUND:
            print("Échec : réseau introuvable (nom faux, ou Wi-Fi en 5 GHz)")
        elif statut == network.STAT_WRONG_PASSWORD:
            print("Échec : mauvais mot de passe")
        else:
            print("Échec, code :", statut)
        wifi.disconnect()
        print("Réseaux visibles :", [n[0] for n in wifi.scan()])
print("Wi-Fi OK, IP :", wifi.ifconfig()[0])
