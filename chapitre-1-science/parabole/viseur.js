// Le viseur et la flèche, dessinés en petites particules lumineuses (comme des étoiles) sur un canvas plein écran.
//
// Avant la 1re flèche : un cercle entier qui tourne doucement et flotte autour de la flèche.
// Au 1er appui : il se coupe en 2 demi-cercles « (  ) » qui s'écartent en douceur.
// L'écart est proportionnel à la distance qui reste jusqu'au signal : on s'éloigne, ils s'écartent ;
// on approche, ils se rapprochent. 2 arcs pâles marquent l'écart maximum : la limite de la zone.
// Signal capté : les 2 moitiés se rattachent, cercle et flèche passent au vert.

const VISEUR = REGLAGES.viseur;
const toileViseur = document.getElementById("viseur");
const dessin = toileViseur.getContext("2d");
let largeurViseur = 0, hauteurViseur = 0;

function ajusterViseur() {
  const dpr = window.devicePixelRatio || 1;
  largeurViseur = innerWidth; hauteurViseur = innerHeight;
  toileViseur.width = Math.round(largeurViseur * dpr);
  toileViseur.height = Math.round(hauteurViseur * dpr);
  dessin.setTransform(dpr, 0, 0, dpr, 0, 0);
}
addEventListener("resize", ajusterViseur);
ajusterViseur();

// Un point lumineux pour toutes les particules
function pointLumineux(hex) {
  const [r, g, b] = [1, 3, 5].map(i => parseInt(hex.slice(i, i + 2), 16));
  const toile = document.createElement("canvas");
  toile.width = toile.height = 32;
  const c = toile.getContext("2d");
  const degrade = c.createRadialGradient(16, 16, 0, 16, 16, 16);
  degrade.addColorStop(0, `rgba(${r},${g},${b},1)`);
  degrade.addColorStop(0.18, `rgba(${r},${g},${b},0.9)`);
  degrade.addColorStop(0.45, `rgba(${r},${g},${b},0.25)`);
  degrade.addColorStop(1, `rgba(${r},${g},${b},0)`);
  c.fillStyle = degrade;
  c.fillRect(0, 0, 32, 32);
  return toile;
}
const pointNormal = pointLumineux(VISEUR.couleur);
const pointCapte = pointLumineux(VISEUR.couleurCapte);

// Une particule
function particule(taille, eclat, flotte) {
  return {
    taille, eclat, flotte,
    rythme: 0.4 + Math.random() * 1.2,
    scintille: 0.8 + Math.random() * 2.5,
    phase: Math.random() * 2 * Math.PI,
  };
}

// Le cercle
const cercle = [];
for (let i = 0; i < VISEUR.particules; i++) {
  const egaree = Math.random() < 0.12, etoile = !egaree && Math.random() < 0.06;
  cercle.push({
    ...particule(etoile ? 9 + Math.random() * 4 : egaree ? 3 + Math.random() * 3 : 4 + Math.random() * 4,
                 etoile ? 1 : egaree ? 0.25 + Math.random() * 0.3 : 0.45 + Math.random() * 0.5,
                 1 + Math.random() * 2.5),
    angle: (i + Math.random() * 0.9) / VISEUR.particules * 2 * Math.PI,
    decalage: (Math.random() + Math.random() - 1) * (egaree ? 14 : 3),   // écart au tracé, en px
  });
}

// La flèche
const SOMMETS = [[0, -VISEUR.fleche.hauteur / 2], [VISEUR.fleche.largeur / 2, VISEUR.fleche.hauteur / 2],
                 [-VISEUR.fleche.largeur / 2, VISEUR.fleche.hauteur / 2]];
const fleche = [];
for (let i = 0; i < VISEUR.fleche.particules; i++) {
  let u = Math.random(), v = Math.random();
  if (u + v > 1) { u = 1 - u; v = 1 - v; }   // tirage uniforme dans le triangle
  const [a, b, c] = SOMMETS;
  fleche.push({ ...particule(3 + Math.random() * 3, 0.5 + Math.random() * 0.5, 0.3 + Math.random() * 0.4),
                x: a[0] + (b[0] - a[0]) * u + (c[0] - a[0]) * v, y: a[1] + (b[1] - a[1]) * u + (c[1] - a[1]) * v });
}

// La limite : 2 arcs de cercle
const limite = [];
for (let i = 0; i < 2 * VISEUR.limite.points; i++) {
  limite.push({ angle: (i + 0.5) / (2 * VISEUR.limite.points) * 2 * Math.PI, taille: 2.5 + Math.random() * 1.5 });
}

// État de l'animation
let tour = 0;                     // rotation du cercle entier (radians)
let ecartLisse = 0;               // l'écart visé, lissé (départ en douceur)
let ecart = 0, vitesseEcart = 0;  // l'écart affiché, qui suit en ressort amorti (arrivée en douceur, léger rebond)
let vert = 0;                     // 0 = couleur normale, 1 = couleur « capté » (fondu)
let angleAffiche = 0;             // angle de la flèche à l'écran (suit l'angle visé en douceur)
let angleVise = 0;                // cumulé, pour tourner par le chemin le plus court
let eclatFleche = 0.5;            // pâle à l'arrêt, franche en mouvement
let apparitionLimite = 0;
let temps = 0;

function lisser(valeur, cible, secondes, constante) {
  return valeur + (cible - valeur) * (1 - Math.exp(-secondes / constante));
}

// Dessine une particule (fondu blanche → verte)
function poser(x, y, taille, alpha) {
  if (alpha <= 0.003) return;
  const demi = taille / 2;
  if (vert < 0.99) {
    dessin.globalAlpha = alpha * (1 - vert);
    dessin.drawImage(pointNormal, x - demi, y - demi, taille, taille);
  }
  if (vert > 0.01) {
    dessin.globalAlpha = alpha * vert;
    dessin.drawImage(pointCapte, x - demi, y - demi, taille, taille);
  }
}

// L'état = { demarre, capte, eloignement (0 = dans le signal, 1 = au plus loin possible), direction {x, y} }
function dessinerViseur(secondes, etat) {
  temps += secondes;
  const ouvert = etat.demarre && !etat.capte;

  const ecartMax = Math.max(40, Math.min(VISEUR.ecartMax, largeurViseur / 2 - VISEUR.rayon - 100));
  const ecartVise = ouvert ? ecartMax * etat.eloignement : 0;

  ecartLisse = lisser(ecartLisse, ecartVise, secondes, VISEUR.duree / 5);
  const raideur = (5 / VISEUR.duree) ** 2, amorti = 2 * VISEUR.rebond * Math.sqrt(raideur);
  const pas = Math.max(1, Math.ceil(secondes / 0.008)), h = secondes / pas;
  for (let i = 0; i < pas; i++) {
    vitesseEcart += (raideur * (ecartLisse - ecart) - amorti * vitesseEcart) * h;
    ecart += vitesseEcart * h;
  }

  // Rotation quand le cercle est fermé
  const ferme = ouvert ? 0 : Math.max(0, 1 - Math.abs(ecart) / 20);
  tour += VISEUR.rotation * ferme * secondes;
  vert = lisser(vert, etat.capte ? 1 : 0, secondes, 0.6);
  apparitionLimite = lisser(apparitionLimite, ouvert ? 1 : 0, secondes, 0.8);

  // La flèche et sa direction
  const bouge = !etat.capte && (etat.direction.x !== 0 || etat.direction.y !== 0);
  if (bouge) {
    const angle = Math.atan2(etat.direction.x, -etat.direction.y);
    angleVise += ((angle - angleVise) % (2 * Math.PI) + 3 * Math.PI) % (2 * Math.PI) - Math.PI;
  }
  angleAffiche = lisser(angleAffiche, angleVise, secondes, 0.09);
  eclatFleche = lisser(eclatFleche, bouge || etat.capte ? 1 : 0.5, secondes, 0.25);

  dessin.clearRect(0, 0, largeurViseur, hauteurViseur);
  dessin.globalCompositeOperation = "lighter";
  const cx = largeurViseur / 2, cy = hauteurViseur / 2 + Math.sin(temps * 0.7) * 3;   // effet de flottemant
  const transparence = etat.demarre ? 1 : 0.75;

  if (VISEUR.visible && apparitionLimite > 0.01) {
    const proche = Math.max(0, (ecart / ecartMax - 0.75) / 0.25);
    const alphaLimite = apparitionLimite * (VISEUR.limite.opacite + 0.35 * proche);
    for (const q of limite) {
      const cote = Math.cos(q.angle) < 0 ? -1 : 1;
      poser(cx + cote * (ecartMax + 12) + Math.cos(q.angle) * VISEUR.rayon, cy + Math.sin(q.angle) * VISEUR.rayon,
            q.taille, alphaLimite);
    }
  }

  // Le cercle (2 demi-cercles)
  if (VISEUR.visible) for (const q of cercle) {
    const base = q.angle + tour;
    const cote = Math.cos(base) < 0 ? -1 : 1;
    const a = base + Math.sin(temps * q.rythme * 0.6 + q.phase) * 0.012;
    const r = VISEUR.rayon + q.decalage + Math.sin(temps * q.rythme + q.phase) * q.flotte;
    poser(cx + cote * ecart + Math.cos(a) * r, cy + Math.sin(a) * r, q.taille,
          transparence * q.eclat * (0.55 + 0.45 * Math.sin(temps * q.scintille + q.phase * 2)));
  }

  // La flèche
  if (VISEUR.fleche.visible) {
    const cos = Math.cos(angleAffiche), sin = Math.sin(angleAffiche);
    for (const q of fleche) {
      const x = q.x + Math.sin(temps * q.rythme + q.phase) * q.flotte;
      const y = q.y + Math.cos(temps * q.rythme * 0.8 + q.phase) * q.flotte;
      poser(cx + x * cos - y * sin, cy + x * sin + y * cos, q.taille,
            eclatFleche * q.eclat * (0.65 + 0.35 * Math.sin(temps * q.scintille + q.phase * 2)));
    }
  }
  dessin.globalAlpha = 1;
  dessin.globalCompositeOperation = "source-over";
}
