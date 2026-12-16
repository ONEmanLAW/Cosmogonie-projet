const FLECHES = {
  ArrowUp: { x: 0, y: -1 }, ArrowDown: { x: 0, y: 1 },
  ArrowLeft: { x: -1, y: 0 }, ArrowRight: { x: 1, y: 0 },
};

const son = new Son(REGLAGES);
const enfoncees = new Set();
let position, cible, capte, carteVisible = REGLAGES.carteVisible;

function nouvellePartie() {
  position = { ...REGLAGES.depart };
  cible = REGLAGES.cible ? { ...REGLAGES.cible } : cibleAuHasard(REGLAGES);
  capte = false;
  son.reprendre();
  enfoncees.clear();
  document.body.classList.remove("capte");
  mettreAJourLeSon();
}

function distanceALaCible() {
  return Math.hypot(position.x - cible.x, position.y - cible.y);
}

function mettreAJourLeSon() {
  const p = proximite(distanceALaCible(), REGLAGES);
  son.changer(valeursDuSon(p, REGLAGES));
  return p;
}

// Le clvier
addEventListener("keydown", e => {
  if (FLECHES[e.key]) {
    e.preventDefault();
    enfoncees.add(e.key);
    son.demarrer();
    document.body.classList.add("demarre");
  } else if (e.key === "r" || e.key === "R") {
    nouvellePartie();
  } else if (e.key === "d" || e.key === "D") {
    carteVisible = !carteVisible;
  }
});
addEventListener("keyup", e => enfoncees.delete(e.key));
addEventListener("blur", () => enfoncees.clear());

// La jauge du signal : barres fixes jusqu'au niveau, quelques barres qui clignotent avec les craquements
const jauge = document.getElementById("jauge");
jauge.hidden = !REGLAGES.jauge.visible;
const cases = [];
for (let i = 0; i < REGLAGES.jauge.cases; i++) {
  const c = document.createElement("div");
  c.couleur = couleurJauge(i / (REGLAGES.jauge.cases - 1));
  jauge.appendChild(c);   // la 1re case ajoutée est en bas (0 %)
  cases.push(c);
}
jauge.style.setProperty("--eteinte", REGLAGES.jauge.eteinte);
let eclat = 0;        // 1 = au moment d'un craquement, puis retombe très vite
let clignotantes = 0; // combien de barres s'allument au-dessus du niveau fixe, tirées à chaque craquement
son.surCraquement = (dansSecondes, force) => setTimeout(() => {
  const [moins, plus] = REGLAGES.jauge.clignotantes;
  eclat = 1;
  clignotantes = Math.round(moins + (plus - moins) * Math.min(1, Math.max(0, (force - 0.4) / 0.6)));
}, dansSecondes * 1000);

// Couleur d'une case : entre les couleurs de REGLAGES.jauge.couleurs (0 = bas, 1 = haut)
function couleurJauge(f) {
  const couleurs = REGLAGES.jauge.couleurs.map(h => [1, 3, 5].map(i => parseInt(h.slice(i, i + 2), 16)));
  const position = f * (couleurs.length - 1), i = Math.min(Math.floor(position), couleurs.length - 2), t = position - i;
  const [a, b] = [couleurs[i], couleurs[i + 1]];
  return `rgb(${a.map((v, k) => Math.round(v + (b[k] - v) * t)).join(",")})`;
}

function dessinerJauge(secondes) {
  eclat *= Math.exp(-secondes / 0.05);
  const niveau = Math.round(proximite(distanceALaCible(), REGLAGES) * cases.length);
  // Les barres validées (fixes) : un peu sous le niveau atteint ; au-dessus, celles qui clignotent
  const fixes = !son.demarre ? 0 : capte ? cases.length : Math.max(0, niveau - 2);
  const haut = son.demarre && !capte && eclat > 0.3 ? fixes + clignotantes : fixes;
  cases.forEach((c, i) => {
    const allumee = i < haut;
    if (c.allumee !== allumee) {
      c.allumee = allumee;
      c.style.background = allumee ? c.couleur : "";
    }
  });
}

// On avance tant qu'une flèche est enfoncée
let avant = performance.now();
function boucle(maintenant) {
  const secondes = Math.min(0.1, (maintenant - avant) / 1000);
  avant = maintenant;

  const direction = { x: 0, y: 0 };
  for (const touche of enfoncees) {
    direction.x += FLECHES[touche].x;
    direction.y += FLECHES[touche].y;
  }
  if (!capte && enfoncees.size) {
    position = deplacer(position, direction, secondes, REGLAGES);
    if (mettreAJourLeSon() === 1 && distanceALaCible() <= REGLAGES.rayon) {
      capte = true;
      enfoncees.clear();
      document.body.classList.add("capte");
      son.valider();
    }
  }
  dessinerJauge(secondes);
  dessinerViseur(secondes, { demarre: son.demarre, capte, direction, eloignement: eloignement(position, cible, REGLAGES) });
  dessinerCarte();
  requestAnimationFrame(boucle);
}

// La carte (touche D, pour qu'on visulise pdt les tests)
const carte = document.getElementById("carte");
function dessinerCarte() {
  carte.hidden = !carteVisible;
  if (!carteVisible) return;
  const c = carte.getContext("2d"), echelle = carte.width / REGLAGES.taille;
  c.clearRect(0, 0, carte.width, carte.height);
  c.strokeStyle = "#444"; c.strokeRect(0.5, 0.5, carte.width - 1, carte.height - 1);
  c.fillStyle = "rgba(90, 160, 255, 0.12)";
  c.beginPath(); c.arc(cible.x * echelle, cible.y * echelle, REGLAGES.portee * echelle, 0, 7); c.fill();
  c.fillStyle = "#5aa0ff";
  c.beginPath(); c.arc(cible.x * echelle, cible.y * echelle, REGLAGES.rayon * echelle, 0, 7); c.fill();
  c.fillStyle = capte ? "#7ee081" : "#fff";
  c.beginPath(); c.arc(position.x * echelle, position.y * echelle, 5, 0, 7); c.fill();
  c.fillStyle = "#aaa"; c.font = "13px system-ui";
  const p = proximite(distanceALaCible(), REGLAGES);
  c.fillText(`signal ${Math.round(p * 100)} %`, 8, carte.height - 10);
}

// L'état envoyé au dashboard (si la page est servie par le serveur du dashboard)
function envoyerEtat() {
  const p = Math.round(proximite(distanceALaCible(), REGLAGES) * 100);
  const mouvement = capte ? "signal capté ✓" : son.demarre ? `cherche · signal ${p} %` : "en attente d'une flèche";
  fetch("/etat", {
    method: "POST", headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ nom: "Parabole", connecte: true, mouvement, signal: p, capte }),
  }).catch(() => {});   // pas de dashboard : tant pis, la page marche seule
}

nouvellePartie();
requestAnimationFrame(boucle);
if (location.protocol.startsWith("http")) setInterval(envoyerEtat, 1000);
