// 0 = loin (au-delà de la portée), 1 = dans le périmètre de la cible
function proximite(distance, reglages) {
  if (distance <= reglages.rayon) return 1;
  const p = 1 - (distance - reglages.rayon) / (reglages.portee - reglages.rayon);
  return Math.min(1, Math.max(0, p));
}

// Les réglages du grésillement pour une proximité : chaque [loin, proche] devient une valeur entre les deux.
// La courbe fait monter le son surtout tout près de la cible.
function valeursDuSon(p, reglages) {
  const t = Math.pow(p, reglages.courbe);
  const valeurs = {};
  for (const [nom, [loin, proche]] of Object.entries(reglages.gresillement)) {
    valeurs[nom] = loin + (proche - loin) * t;
  }
  return valeurs;
}

// Un pas de déplacement : direction = {x: -1, 0 ou 1, y: ...}, secondes écoulées depuis le dernier pas.
// On reste dans l'espace. En diagonale (2 flèches), même vitesse.
function deplacer(position, direction, secondes, reglages) {
  const longueur = Math.hypot(direction.x, direction.y);
  if (longueur === 0) return position;
  const pas = reglages.vitesse * secondes / longueur;
  const borner = v => Math.min(reglages.taille, Math.max(0, v));
  return { x: borner(position.x + direction.x * pas), y: borner(position.y + direction.y * pas) };
}

// La distance à la cible pour laquelle la jauge affiche ce niveau (en barres)
function distancePourNiveau(niveau, reglages) {
  const p = niveau / reglages.jauge.cases;
  return reglages.rayon + (1 - p) * (reglages.portee - reglages.rayon);
}

// Une cible au hasard : assez loin du départ pour que la jauge y soit au plus à niveauMaxDepart,
// mais à portée (on entend déjà un peu le grésillement), et pas collée au bord.
function cibleAuHasard(reglages, hasard = Math.random) {
  const marge = reglages.rayon * 2;
  const loinMin = distancePourNiveau(reglages.niveauMaxDepart, reglages);
  const loinMax = reglages.portee - 1;
  for (let essai = 0; essai < 1000; essai++) {
    const angle = hasard() * 2 * Math.PI, distance = loinMin + hasard() * (loinMax - loinMin);
    const cible = {
      x: reglages.depart.x + Math.cos(angle) * distance,
      y: reglages.depart.y + Math.sin(angle) * distance,
    };
    if (cible.x >= marge && cible.x <= reglages.taille - marge && cible.y >= marge && cible.y <= reglages.taille - marge) {
      return cible;
    }
  }
  console.warn("Parabole : pas de place pour cacher le signal assez loin, agrandir taille dans reglages.js");
  return { x: marge, y: marge };
}

// Éloignement pour le viseur : 0 dans le périmètre du signal, 1 au point de l'espace le plus loin du signal (un coin).
// Proportionnel à la distance, sans limite de portée : on s'éloigne, ça continue de s'écarter.
function eloignement(position, cible, reglages) {
  const coins = [[0, 0], [reglages.taille, 0], [0, reglages.taille], [reglages.taille, reglages.taille]];
  const plusLoin = Math.max(...coins.map(([x, y]) => Math.hypot(x - cible.x, y - cible.y)));
  const distance = Math.hypot(position.x - cible.x, position.y - cible.y);
  return Math.min(1, Math.max(0, (distance - reglages.rayon) / (plusLoin - reglages.rayon)));
}
