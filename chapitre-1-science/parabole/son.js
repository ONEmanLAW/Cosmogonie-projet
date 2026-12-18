class Son {
  constructor(reglages) {
    this.reglages = reglages;
    this.demarre = false;
    this.valeurs = valeursDuSon(0, reglages);
  }

  // Les navigateurs n'acceptent de jouer du son qu'après un geste du visiteur : on démarre à la 1re touche.
  async demarrer() {
    if (this.demarre) return;
    this.demarre = true;
    const ctx = this.ctx = new AudioContext();

    const sortie = ctx.createDynamicsCompressor();
    sortie.connect(ctx.destination);

    // Le fond
    this.fond = this.lireFond();
    this.ancienFond = null;
    this.debutFondu = performance.now();
    setInterval(() => this.relayerFond(), 100);

    // Le filtre radio
    this.filtre = ctx.createBiquadFilter();
    this.filtre.type = "bandpass";
    this.filtre.Q.value = 2.5;   // bande étroite : on entend bien le son monter vers l'aigu
    const remonter = ctx.createGain();
    remonter.gain.value = 2.5;   // le filtre étroit retire du volume : on le rend (le compresseur évite la saturation)
    this.gainGresillement = ctx.createGain();   // pour effacer le grésillement à la validation
    this.filtre.connect(remonter).connect(this.gainGresillement).connect(sortie);
    this.sortie = sortie;

    // Le bruit blanc (2 s, en boucle)
    const duree = 2 * ctx.sampleRate;
    this.bruit = ctx.createBuffer(1, duree, ctx.sampleRate);
    const donnees = this.bruit.getChannelData(0);
    for (let i = 0; i < duree; i++) donnees[i] = Math.random() * 2 - 1;

    // Le souffle continu
    this.gainSouffle = ctx.createGain();
    this.gainSouffle.gain.value = 0;
    const souffle = ctx.createBufferSource();
    souffle.buffer = this.bruit;
    souffle.loop = true;
    souffle.connect(this.gainSouffle).connect(this.filtre);
    souffle.start();

    this.appliquer();
    this.prochainCraquement = ctx.currentTime + 0.1;
    setInterval(() => this.programmerCraquements(), 50);
  }

  // Un lecteur neuf repart toujours du début (le fichier est déjà en cache : rien n'est retéléchargé)
  lireFond() {
    const lecteur = new Audio(this.reglages.fond.fichier);
    lecteur.volume = 0;
    lecteur.play().catch(e => console.warn("fond sonore impossible à lire :", e));
    return lecteur;
  }

  // Toutes les 0,1 s : à « fondu » secondes de la fin, un nouveau lecteur démarre ; les volumes se croisent
  relayerFond() {
    const { volume, fondu } = this.reglages.fond;
    if (this.debutFondu === null) {
      if (!(this.fond.duration - this.fond.currentTime < fondu)) return;
      this.ancienFond = this.fond;
      this.fond = this.lireFond();
      this.debutFondu = performance.now();
    }
    const t = Math.min(1, (performance.now() - this.debutFondu) / 1000 / fondu);
    this.fond.volume = volume * t;
    if (this.ancienFond) this.ancienFond.volume = volume * (1 - t);
    if (t === 1) {
      if (this.ancienFond) this.ancienFond.pause();
      this.ancienFond = null;
      this.debutFondu = null;
    }
  }

  changer(valeurs) {
    this.valeurs = valeurs;
    if (this.demarre) this.appliquer();
  }

  // Changements lissés (0,1 s) pour éviter les clics
  appliquer() {
    const t = this.ctx.currentTime;
    this.filtre.frequency.setTargetAtTime(this.valeurs.aigu, t, 0.1);
    this.gainSouffle.gain.setTargetAtTime(this.valeurs.souffle, t, 0.1);
  }

  // On programme à l'avance les craquements des 0,2 prochaines secondes (précis même si l'onglet rame).
  // L'écart entre deux craquements est tiré au hasard autour de 1 / craquementsParSeconde : ça sonne « radio ».
  programmerCraquements() {
    const ctx = this.ctx;
    while (this.prochainCraquement < ctx.currentTime + 0.2) {
      if (this.prochainCraquement >= ctx.currentTime) this.craquement(this.prochainCraquement);
      const ecartMoyen = 1 / this.valeurs.craquementsParSeconde;
      this.prochainCraquement = Math.max(ctx.currentTime, this.prochainCraquement) - Math.log(1 - Math.random()) * ecartMoyen;
    }
  }

  craquement(quand) {
    const ctx = this.ctx;
    const duree = 0.004 + Math.random() * 0.025;
    const force = this.valeurs.volume * (0.4 + Math.random() * 0.6);
    const source = ctx.createBufferSource();
    source.buffer = this.bruit;
    const gain = ctx.createGain();
    gain.gain.setValueAtTime(force, quand);
    gain.gain.exponentialRampToValueAtTime(0.001, quand + duree);
    source.connect(gain).connect(this.filtre);
    source.start(quand, Math.random() * 1.9, duree + 0.01);
    if (this.surCraquement) this.surCraquement(quand - ctx.currentTime, force / Math.max(this.valeurs.volume, 0.001));
  }

  // Le son de validation : signal capté
  // 3 bips courts de télémétrie (comme un satellite qui répond), puis un accord de sons purs
  // (do, sol, do, sol, ré : des quintes, son « spatial ») qui monte doucement et s'éteint dans un écho.
  valider() {
    if (!this.demarre) return;
    const ctx = this.ctx, t = ctx.currentTime, reglage = this.reglages.validation;
    if (reglage.couperGresillement) {
      this.gainGresillement.gain.setTargetAtTime(0.08, t + 0.3, 0.5);
    }
    const volume = ctx.createGain();
    volume.gain.value = reglage.volume;
    volume.connect(this.sortie);

    // Écho spatial : un délai qui se répète en s'atténuant
    const echo = ctx.createDelay(1);
    echo.delayTime.value = 0.33;
    const retour = ctx.createGain();
    retour.gain.value = 0.4;
    echo.connect(retour).connect(echo);
    echo.connect(volume);

    const sonPur = (frequence, debut, monte, duree, force) => {
      const osc = ctx.createOscillator(), gain = ctx.createGain();
      osc.frequency.value = frequence;
      gain.gain.setValueAtTime(0, t + debut);
      gain.gain.linearRampToValueAtTime(force, t + debut + monte);
      gain.gain.exponentialRampToValueAtTime(0.0001, t + debut + duree);
      osc.connect(gain);
      gain.connect(volume);
      gain.connect(echo);
      osc.start(t + debut);
      osc.stop(t + debut + duree + 0.05);
    };
    for (let i = 0; i < 3; i++) sonPur(1320, i * 0.14, 0.005, 0.08, 0.25);   // bip bip bip
    [261.63, 392.0, 523.25, 783.99, 1174.66].forEach((frequence, i) => {
      sonPur(frequence, 0.5 + i * 0.12, 0.5, 4.5, 0.16);
      sonPur(frequence * 1.003, 0.5 + i * 0.12, 0.5, 4.5, 0.08);
    });
  }

  reprendre() {
    if (this.demarre) this.gainGresillement.gain.setTargetAtTime(1, this.ctx.currentTime, 0.1);
  }
}
