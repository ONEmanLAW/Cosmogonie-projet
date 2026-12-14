// Ce script sert aux 2 pages : index.html (le tableau) et appareil.html (la page d'un appareil).

// Chapitres éteints depuis le dashboard
const chapitresEteints = [];

// Les journaux (logs) reçus du serveur : { "serveur": [...], "Rover": [...] }
let journaux = {};

// Sur appareil.html?nom=Rover : le nom de l'appareil affiché
const NOM_PAGE = new URLSearchParams(location.search).get("nom");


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
  journaux = reponse.journaux || {};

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


// Affiche un journal dans sa zone. Reste collé en bas, sauf si on a remonté pour lire.
function afficherJournal(id, lignes) {
  const zone = document.getElementById(id);
  if (!zone) return;
  const etaitEnBas = zone.scrollTop + zone.clientHeight >= zone.scrollHeight - 5;
  zone.textContent = (lignes || []).join("\n") || "(rien pour l'instant)";
  if (etaitEnBas) zone.scrollTop = zone.scrollHeight;
}


function afficher() {
  if (document.getElementById("chapitres")) afficherTableau();
  if (document.getElementById("fiche")) afficherAppareil();
  afficherJournal("journal-serveur", journaux.serveur);
  afficherJournal("journal-appareil", journaux[NOM_PAGE]);
}


// La page d'un appareil : état, bouton, caméra
function afficherAppareil() {
  const appareil = APPAREILS.find(a => a.nom === NOM_PAGE);
  if (!appareil) {
    document.getElementById("titre").textContent = "Appareil inconnu : " + NOM_PAGE;
    return;
  }
  document.getElementById("titre").textContent = appareil.nom;
  document.getElementById("fiche").innerHTML = etatAppareil(appareil) + " " + boutonAppareil(appareil);

  // La caméra : visible seulement quand le programme tourne
  const camera = document.getElementById("camera");
  const allumee = appareil.camera && (appareil.programmeTourne || appareil.envoieDesMessages);
  if (allumee && !camera.src) camera.src = "/camera?nom=" + encodeURIComponent(appareil.nom);
  camera.hidden = !allumee;
  document.getElementById("camera-eteinte").hidden = allumee;
}


// La page principale : un tableau par chapitre
function afficherTableau() {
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
      html += '<td><a href="appareil.html?nom=' + encodeURIComponent(appareil.nom) + '">' + appareil.nom +
              ' <span class="indice">caméra et journal →</span></a></td>';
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
