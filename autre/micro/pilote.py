"""Le pilote : exécute les ordres compris à la voix, un par un, sur le rover.

    executer([ordres])  remplace ce qui était prévu par cette nouvelle liste (un STOP vide tout)
    pause()             quelqu'un commence à parler : le rover s'arrête TOUT DE SUITE, sans attendre
                        que la phrase soit finie et comprise (c'est ce qui rend le « stop » rapide)
    reprendre()         la phrase ne contenait pas d'ordre : le rover reprend où il en était

Chaque mouvement s'arrête tout seul : avance / recule après leur durée, un virage une fois l'angle atteint
(et au plus DUREE_MAX_VIRAGE secondes, par sécurité).
"""
import threading, time

DUREE_MAX_VIRAGE = 3  # secondes : un virage est coupé après ce temps quoi qu'il arrive (sécurité)


class Pilote:
    def __init__(self, rover, raconter=print):
        """raconter(texte) : appelé à chaque chose que fait le rover (pour le journal et le dialogue)."""
        self.rover, self.raconter = rover, raconter
        self.verrou = threading.Lock()
        self.a_faire = []        # les ordres suivants
        self.en_cours = None     # l'ordre en train d'être exécuté
        self.fin = 0.0           # quand l'ordre en cours doit finir
        self.en_pause = False
        self.reste = 0.0         # pendant une pause : le temps qu'il restait à l'ordre en cours
        threading.Thread(target=self._boucle, daemon=True).start()

    def executer(self, ordres):
        with self.verrou:
            self.en_pause = False
            self.a_faire, self.en_cours = list(ordres), None
            if ordres and ordres[0].action == "STOP":
                self.a_faire = []
                self.rover.move = "STOP"
                self.raconter("■ stop")
                return
            if len(ordres) > 1:
                self.raconter("programme : " + " → ".join(str(o) for o in ordres))
            self._suivant()

    def pause(self):
        with self.verrou:
            if self.en_cours is None or self.en_pause:
                return
            self.en_pause = True
            if self.en_cours.action == "TOURNE":  # le temps qu'il restait au virage lui-même (au moins 0,4 s)
                self.reste = max(0.4, self.rover.fin_virage - time.time())
            else:
                self.reste = max(0.0, self.fin - time.time())
            self.rover.move = "STOP"
            self.raconter("⏸ pause : quelqu'un parle")

    def reprendre(self):
        with self.verrou:
            if not self.en_pause:
                return
            self.en_pause = False
            ordre = self.en_cours
            self.raconter(f"▶ reprend : {ordre}")
            if ordre.action == "TOURNE":
                self.rover.reprendre_virage(min(self.reste, DUREE_MAX_VIRAGE))
                self.fin = time.time() + DUREE_MAX_VIRAGE
            else:
                self.rover.move = ordre.moteurs()
                self.fin = time.time() + self.reste

    # --- Dans le thread du pilote ---

    def _suivant(self):
        """Lance l'ordre suivant (verrou déjà pris), ou s'arrête s'il n'y en a plus."""
        if not self.a_faire:
            if self.en_cours is not None:
                self.raconter("■ fini")
            self.en_cours = None
            self.rover.move = "STOP"
            return
        ordre = self.en_cours = self.a_faire.pop(0)
        self.raconter(f"▶ {ordre}")
        if ordre.action == "TOURNE":
            self.fin = time.time() + DUREE_MAX_VIRAGE
            self.rover.tourner(ordre.angle)  # repasse tout seul à STOP une fois l'angle atteint
        else:
            self.fin = time.time() + ordre.duree
            self.rover.move = ordre.moteurs()

    def _boucle(self):
        while True:
            time.sleep(0.05)
            with self.verrou:
                if self.en_cours is None or self.en_pause:
                    continue
                virage_fini = self.en_cours.action == "TOURNE" and self.rover.move == "STOP"
                if virage_fini or time.time() > self.fin:
                    self._suivant()
