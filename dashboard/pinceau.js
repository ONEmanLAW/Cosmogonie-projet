// Tableau du pinceau (pinceau.html).
// Le pinceau envoie sa position x, y (0, 0 = centre). Le point rouge la suit, et chaque morceau
// de la lettre T s'allume quand le point passe dessus. Rien ne s'éteint : les faux mouvements ne gâchent rien.

const RAYON = 60;       // à moins de 60 px du point, un morceau de lettre s'allume (plus grand = plus facile)
const EPAISSEUR = 28;   // épaisseur de la lettre à l'écran (rayon des morceaux, en px)
const OBJECTIF = 0.85;  // 85 % de la lettre allumée = Bravo
const GRAND_SAUT = 250; // le pinceau saute de plus de 250 px d'un coup (recentrer, recalibrer) : on n'allume pas le trajet
const LISSAGE = 0.35;   // à chaque image, le point fait 35 % du chemin vers la position reçue : il glisse au lieu de sauter
const TRAINEE = 40;     // nombre de positions récentes dessinées en trait d'encre derrière le point

// La lettre T : ses traits, en pixels sur le tableau de 800 x 600
const TRAITS = [
  [200, 150, 600, 150],  // la barre du haut
  [400, 150, 400, 480],  // la barre verticale
];

// Chaque trait est découpé en petits morceaux, tous les 16 px
const morceaux = [];
for (const [x1, y1, x2, y2] of TRAITS) {
  const n = Math.round(Math.hypot(x2 - x1, y2 - y1) / 16);
  for (let i = 0; i <= n; i++) {
    morceaux.push({ x: x1 + (x2 - x1) * i / n, y: y1 + (y2 - y1) * i / n, allume: false });
  }
}

const tableau = document.getElementById("tableau");
const dessin = tableau.getContext("2d");
let cible = null;        // la dernière position reçue du pinceau
let saut = false;        // la dernière position reçue est un grand saut (pas un vrai mouvement)
let point = null;        // la position affichée du point rouge : elle glisse vers la cible
const trace = [];        // les positions récentes du point, pour la traînée d'encre
let dernierMessage = 0;  // l'heure du dernier message du pinceau
let fini = false;


// Distance entre un morceau et le trajet du point (de a à b) : un mouvement rapide allume tout ce qu'il traverse
function distance(m, a, b) {
  const dx = b.x - a.x, dy = b.y - a.y;
  const longueur = dx * dx + dy * dy;
  const t = longueur ? Math.max(0, Math.min(1, ((m.x - a.x) * dx + (m.y - a.y) * dy) / longueur)) : 0;
  return Math.hypot(m.x - (a.x + t * dx), m.y - (a.y + t * dy));
}


function dessiner() {
  dessin.clearRect(0, 0, tableau.width, tableau.height);

  // La lettre : gris = pas encore fait, doré = fait
  for (const m of morceaux) {
    dessin.fillStyle = m.allume ? "#f5c542" : "#2a2a35";
    dessin.beginPath();
    dessin.arc(m.x, m.y, EPAISSEUR, 0, 2 * Math.PI);
    dessin.fill();
  }

  // La traînée d'encre derrière le point
  if (trace.length > 1) {
    dessin.strokeStyle = "rgba(230, 50, 50, 0.5)";
    dessin.lineWidth = 6;
    dessin.lineCap = dessin.lineJoin = "round";
    dessin.beginPath();
    dessin.moveTo(trace[0].x, trace[0].y);
    for (const p of trace) dessin.lineTo(p.x, p.y);
    dessin.stroke();
  }

  // Le point rouge
  if (point) {
    dessin.fillStyle = "#e33";
    dessin.strokeStyle = "#fff";
    dessin.lineWidth = 2;
    dessin.beginPath();
    dessin.arc(point.x, point.y, 10, 0, 2 * Math.PI);
    dessin.fill();
    dessin.stroke();
  }

  const allumes = morceaux.filter(m => m.allume).length / morceaux.length;
  document.getElementById("progression").textContent = "Lettre T : " + Math.round(allumes * 100) + " %";
  if (allumes >= OBJECTIF && !fini) {
    fini = true;
    for (const m of morceaux) m.allume = true;  // la lettre finit entièrement dorée sous le Bravo
    document.getElementById("bravo").hidden = false;
    dessiner();
  }
}


// Chaque nouvelle position du pinceau, envoyée en direct par le serveur (50 fois par seconde)
function nouvellePosition(x, y) {
  const nouvelle = { x: tableau.width / 2 + x, y: tableau.height / 2 + y };
  saut = !cible || Math.hypot(nouvelle.x - cible.x, nouvelle.y - cible.y) > GRAND_SAUT;
  cible = nouvelle;
}


// À chaque image de l'écran (~60 fois par seconde) : le point glisse vers la cible et allume ce qu'il traverse
function animer() {
  if (cible) {
    const nouveau = saut || !point
      ? cible
      : { x: point.x + (cible.x - point.x) * LISSAGE, y: point.y + (cible.y - point.y) * LISSAGE };
    if (saut) {
      trace.length = 0;  // pas de trait d'encre à travers tout le tableau
      saut = false;
    }
    const depart = trace.length ? point : nouveau;
    if (!fini) {
      for (const m of morceaux) {
        if (distance(m, depart, nouveau) < RAYON) m.allume = true;
      }
    }
    trace.push(nouveau);
    if (trace.length > TRAINEE) trace.shift();
    point = nouveau;
  }
  dessiner();
  requestAnimationFrame(animer);
}


function recommencer() {
  for (const m of morceaux) m.allume = false;
  trace.length = 0;
  fini = false;
  document.getElementById("bravo").hidden = true;
  dessiner();
}


// Bouton « Recalibrer » : le serveur transmet l'ordre au pinceau, qui remesure son gyroscope (2 s immobile)
function recalibrer(bouton) {
  fetch("/ordre", {
    method: "POST",
    headers: { "Content-Type": "application/json", "X-Cosmogonie": "1" },
    body: JSON.stringify({ nom: "Pinceau", ordre: "calibrer" }),
  }).then(reponse => {
    bouton.textContent = reponse.ok ? "Ne bouge pas… (2 s)" : "Pinceau pas connecté";
    setTimeout(() => { bouton.textContent = "Recalibrer"; }, 2500);
  });
}


// En direct depuis le serveur (« Server-Sent Events ») : un message à chaque mouvement
new EventSource("/flux?nom=Pinceau").onmessage = evenement => {
  const etat = JSON.parse(evenement.data);
  dernierMessage = Date.now();
  if (typeof etat.x === "number" && typeof etat.y === "number") nouvellePosition(etat.x, etat.y);
};

// En haut à droite : le pinceau envoie-t-il bien sa position ?
setInterval(() => {
  document.getElementById("etat-pinceau").innerHTML = Date.now() - dernierMessage < 1000
    ? '<span class="en-ligne">● pinceau connecté</span>'
    : '<span class="hors-ligne">● pinceau pas connecté</span> <span class="gris">(serveur connecté ? pinceau allumé ?)</span>';
}, 500);

animer();
