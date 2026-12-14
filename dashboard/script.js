// Chapitres éteints depuis le dashboard
const chapitresEteints = [];


// Le texte de la colonne « État »
function etatAppareil(appareil) {
  if (chapitresEteints.includes(appareil.chapitre)) {
    return '<span class="desactive">désactivé</span>';
  }
  if (appareil.programmeTourne && !appareil.envoieDesMessages) {
    return '<span class="attention">● démarrage du programme…</span>';
  }
  if (!appareil.envoieDesMessages) {
    return '<span class="hors-ligne">● programme pas lancé</span>';
  }
  if (!appareil.connecte) {
    return '<span class="attention">● programme lancé, appareil pas encore connecté</span>';
  }
  return '<span class="en-ligne">● en ligne</span> · ' + appareil.mouvement;
}


// Le bouton de la ligne : Lancer (vert) ou Arrêter (rouge)
function boutonAppareil(appareil) {
  if (!appareil.aUnProgramme || chapitresEteints.includes(appareil.chapitre)) {
    return "";
  }
  if (appareil.programmeTourne || appareil.envoieDesMessages) {
    return '<button class="bouton-desactiver" onclick="commande(\'/arreter\', \'' + appareil.nom + '\')">Arrêter</button>';
  }
  return '<button class="bouton-activer" onclick="commande(\'/lancer\', \'' + appareil.nom + '\')">Lancer</button>';
}


// Demande au serveur de lancer ou d'arrêter le programme d'un appareil
function commande(action, nom) {
  fetch(action, {
    method: "POST",
    headers: { "Content-Type": "application/json", "X-Cosmogonie": "1" },
    body: JSON.stringify({ nom: nom }),
  }).then(lireEtat);
}


// Désactiver un chapitre arrête aussi les programmes de ses appareils
function allumerOuEteindre(chapitre) {
  if (chapitresEteints.includes(chapitre)) {
    chapitresEteints.splice(chapitresEteints.indexOf(chapitre), 1);
  } else {
    chapitresEteints.push(chapitre);
    for (const appareil of APPAREILS) {
      if (appareil.chapitre === chapitre && appareil.aUnProgramme) {
        commande("/arreter", appareil.nom);
      }
    }
  }
  afficher();
}


// Met à jour les appareils avec ce que le serveur a reçu.
// Un appareil qui n'a rien envoyé depuis 3 secondes est considéré comme arrêté.
function appliquerEtat(reponse) {
  const etats = reponse.appareils || {};
  const programmes = reponse.programmes || {};

  for (const appareil of APPAREILS) {
    const etat = etats[appareil.nom];
    appareil.aUnProgramme = appareil.nom in programmes;               // on peut le lancer depuis le dashboard
    appareil.programmeTourne = programmes[appareil.nom] === true;     // lancé depuis le dashboard
    appareil.envoieDesMessages = etat !== undefined && etat.secondes < 3;
    appareil.connecte = appareil.envoieDesMessages && etat.connecte;
    appareil.mouvement = appareil.connecte ? etat.mouvement : null;
  }
  afficher();
}


// Demande l'état au serveur. S'il ne répond pas, tout est considéré arrêté.
function lireEtat() {
  fetch("/etat")
    .then(reponse => reponse.json())
    .then(appliquerEtat)
    .catch(() => appliquerEtat({}));
}


function afficher() {
  const enLigne = APPAREILS.filter(a => a.connecte).length;
  document.getElementById("resume").textContent = enLigne + " / " + APPAREILS.length + " appareils en ligne";

  let html = "";

  for (const chapitre of CHAPITRES) {
    const appareils = APPAREILS.filter(a => a.chapitre === chapitre);
    if (appareils.length === 0) continue;  // pas d'appareil dans ce chapitre pour l'instant

    html += "<h2>" + chapitre;
    if (chapitresEteints.includes(chapitre)) {
      html += ' <button class="bouton-activer" onclick="allumerOuEteindre(\'' + chapitre + '\')">Activer</button>';
    } else {
      html += ' <button class="bouton-desactiver" onclick="allumerOuEteindre(\'' + chapitre + '\')">Désactiver</button>';
    }
    html += "</h2>";

    html += "<table><tr><th>Appareil</th><th>État</th><th>Connexion</th><th></th></tr>";
    for (const appareil of appareils) {
      html += "<tr>";
      html += "<td>" + appareil.nom + "</td>";
      html += "<td>" + etatAppareil(appareil) + "</td>";
      html += "<td>" + appareil.connexion + "</td>";
      html += "<td>" + boutonAppareil(appareil) + "</td>";
      html += "</tr>";
    }
    html += "</table>";
  }

  document.getElementById("chapitres").innerHTML = html;
}


afficher();

// En direct seulement si la page est ouverte via le serveur (http://localhost:8000)
if (location.protocol !== "file:") {
  lireEtat();
  setInterval(lireEtat, 1000);
}
