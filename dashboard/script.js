// Ce script sert aux 2 pages : index.html (le tableau) et appareil.html (la page d'un appareil).

// Chapitres éteints depuis le dashboard (gardés si on recharge la page)
const chapitresEteints = JSON.parse(localStorage.getItem("chapitresEteints") || "[]");

// false = le serveur ne répond pas (pas lancé, ou arrêté avec Ctrl+C)
let serveurJoignable = true;

// Les journaux (logs) reçus du serveur : { "serveur": [...], "Rover": [...] }
let journaux = {};

// Les 30 dernières lignes du dialogue : [{ numero, heure, nom, qui, texte, ordre, secondes }, ...]
// qui = "humain" (une phrase entendue + l'ordre compris) ou "rover" (ce qu'il fait : ▶ AVANCE 3 s, ■ stop...)
let paroles = [];

// Sur la page du micro : TOUT le dialogue depuis le lancement du serveur (on ne demande que les nouvelles lignes)
let dialogue = [];

// Sur appareil.html?nom=Rover : le nom de l'appareil affiché
const NOM_PAGE = new URLSearchParams(location.search).get("nom");


// Le texte de la colonne « État »
function etatAppareil(appareil) {
  if (chapitresEteints.includes(appareil.chapitre)) {
    return '<span class="desactive">désactivé</span>';
  }
  if (appareil.page && !appareil.envoieDesMessages) {
    return '<span class="hors-ligne">● page pas ouverte</span>';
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


// Le bouton de la ligne : Lancer (vert) ou Arrêter (rouge), et le choix de la caméra
function boutonAppareil(appareil) {
  if (chapitresEteints.includes(appareil.chapitre) || !serveurJoignable) {
    return "";
  }
  if (appareil.page) {
    // Une page web : elle s'ouvre dans un nouvel onglet (sur l'écran du visiteur), rien à lancer
    return '<span class="commandes"><a class="bouton-activer bouton-lien" href="' + appareil.page +
           '" target="_blank">Ouvrir</a></span>';
  }
  if (!appareil.aUnProgramme) {
    // Le serveur a été lancé avant qu'on ajoute cet appareil dans PROGRAMMES (dashboard/serveur.py)
    return '<span class="attention indice-relancer">redémarre le serveur (Ctrl+C puis ./lancer-mac.sh)</span>';
  }
  let html = appareil.camera ? choixCamera(appareil) : "";
  if (appareil.programmeTourne || appareil.envoieDesMessages) {
    html += '<button class="bouton-desactiver" onclick="commande(\'/arreter\', \'' + appareil.nom + '\')">Arrêter</button>';
  } else {
    html += '<button class="bouton-activer" onclick="commande(\'/lancer\', \'' + appareil.nom + '\')">Lancer</button>';
  }
  return '<span class="commandes">' + html + "</span>";
}


// La caméra à utiliser : son numéro pour OpenCV (0, 1...), choisi dans le menu et gardé par le navigateur
function cameraChoisie(nom) {
  return localStorage.getItem("camera-" + nom) || "0";
}

// Les caméras branchées, avec leur nom (« iPhone 14 », « FaceTime HD »), données par le serveur (GET /cameras).
// Liste vide (pas un Mac, ou serveur trop ancien) : le menu propose les numéros 0, 1, 2.
let cameras = [];

function lireCameras() {
  fetch("/cameras")
    .then(reponse => reponse.json())
    .then(reponse => { cameras = reponse.cameras || []; afficher(); })
    .catch(() => {});
}

function choixCamera(appareil) {
  const choisie = cameraChoisie(appareil.nom);
  const liste = cameras.length ? [...cameras] : ["0", "1", "2"].map(n => ({ numero: n, nom: "caméra " + n }));
  if (!liste.some(c => c.numero === choisie)) {
    liste.push({ numero: choisie, nom: "caméra " + choisie + " (absente)" });  // choisie avant, débranchée depuis
  }
  let html = '<select class="choix-camera" title="Quelle caméra filme ?" ' +
             'onchange="changerCamera(\'' + appareil.nom + '\', this.value)">';
  for (const camera of liste) {
    const option = document.createElement("option");  // le nom vient de l'ordinateur : on l'échappe
    option.value = camera.numero;
    option.textContent = camera.nom;
    if (camera.numero === choisie) option.setAttribute("selected", "");
    html += option.outerHTML;
  }
  return html + "</select>";
}

// Changer de caméra pendant que le programme tourne : on le relance avec la nouvelle
function changerCamera(nom, numero) {
  localStorage.setItem("camera-" + nom, numero);
  const appareil = APPAREILS.find(a => a.nom === nom);
  if (appareil.programmeTourne || appareil.envoieDesMessages) {
    commande("/arreter", nom).then(() => commande("/lancer", nom));
  }
}


// Demande au serveur de lancer ou d'arrêter le programme d'un appareil
function commande(action, nom) {
  const appareil = APPAREILS.find(a => a.nom === nom);
  const corps = { nom: nom };
  if (appareil && appareil.camera) corps.camera = cameraChoisie(nom);
  return fetch(action, {
    method: "POST",
    headers: { "Content-Type": "application/json", "X-Cosmogonie": "1" },
    body: JSON.stringify(corps),
  })
    .then(reponse => {
      if (!reponse.ok) {
        alert("Le serveur a refusé « " + action + " » pour " + nom + " (erreur " + reponse.status + ").\n" +
              "Redémarre le serveur (Ctrl+C puis ./lancer-mac.sh) et recharge la page.");
      }
    })
    .catch(() => alert("Le serveur ne répond pas : lance-le avec ./lancer-mac.sh (ou lancer-windows.bat)."))
    .then(lireEtat);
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
  localStorage.setItem("chapitresEteints", JSON.stringify(chapitresEteints));
  afficher();
}


// Met à jour les appareils avec ce que le serveur a reçu.
// Un appareil qui n'a rien envoyé depuis 3 secondes est considéré comme arrêté.
function appliquerEtat(reponse) {
  const etats = reponse.appareils || {};
  const programmes = reponse.programmes || {};
  journaux = reponse.journaux || {};
  paroles = reponse.paroles || [];
  const dernier = paroles.length ? paroles[paroles.length - 1].numero : 0;
  if (dialogue.length && dernier < dialogue[dialogue.length - 1].numero) dialogue = [];  // le serveur a redémarré

  for (const appareil of APPAREILS) {
    const etat = etats[appareil.nom];
    appareil.aUnProgramme = appareil.nom in programmes;               // on peut le lancer depuis le dashboard
    appareil.programmeTourne = programmes[appareil.nom] === true;     // lancé depuis le dashboard
    appareil.envoieDesMessages = etat !== undefined && etat.secondes < 3;
    appareil.connecte = appareil.envoieDesMessages && etat.connecte;
    appareil.mouvement = appareil.connecte ? etat.mouvement : null;
    appareil.etat = appareil.connecte ? etat : null;                // tout ce qu'il a envoyé (ex. étapes d'Atomes)
  }
  afficher();
}


// Demande l'état au serveur. S'il ne répond pas, tout est considéré arrêté.
function lireEtat() {
  fetch("/etat")
    .then(reponse => reponse.json())
    .then(reponse => { serveurJoignable = true; appliquerEtat(reponse); })
    .catch(() => { serveurJoignable = false; appliquerEtat({}); });
}


// Remplace le contenu d'une zone seulement s'il a changé. Sinon, reconstruire chaque seconde
// ferait rater les clics (bouton remplacé entre l'appui et le relâchement) et fermerait les menus ouverts.
function remplacerSiChange(zone, html) {
  if (zone.dataset.html !== html) {
    zone.dataset.html = html;
    zone.innerHTML = html;
  }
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
  // Page principale : seulement ce qu'on a dit. Page du micro : tout le dialogue, avec ce que fait le rover.
  afficherParoles("paroles", paroles.filter(p => p.qui !== "rover"));
  afficherParoles("dialogue", dialogue);
}


// Page du micro : demande au serveur les lignes du dialogue qu'on n'a pas encore
function lireDialogue() {
  const zone = document.getElementById("dialogue");
  if (!zone || zone.hidden) return;
  const depuis = dialogue.length ? dialogue[dialogue.length - 1].numero : 0;
  fetch("/dialogue?depuis=" + depuis)
    .then(reponse => reponse.json())
    .then(reponse => {
      dialogue = dialogue.concat(reponse.paroles || []);
      afficherParoles("dialogue", dialogue);
    })
    .catch(() => {});
}


// Une ligne par phrase = heure · « phrase » → ORDRE (temps de l'IA), et pour le rover : heure · ▶ ce qu'il fait
// Construit avec textContent : une phrase entendue ne peut pas injecter de HTML dans la page.
function afficherParoles(id, liste) {
  const zone = document.getElementById(id);
  if (!zone || zone.hidden) return;
  const version = liste.length + "/" + (liste.length && liste[liste.length - 1].numero);
  if (zone.dataset.lignes === version) return;  // rien de nouveau : on ne reconstruit pas (le texte reste sélectionnable)
  zone.dataset.lignes = version;
  const etaitEnBas = zone.scrollTop + zone.clientHeight >= zone.scrollHeight - 5;
  zone.replaceChildren();
  if (liste.length === 0) {
    zone.textContent = "Rien entendu pour l'instant. Lance « Micro » et parle !";
  }
  for (const parole of liste) {
    const ligne = document.createElement("div");
    ligne.className = "parole";
    const ajouter = (classe, texte) => {
      const morceau = document.createElement("span");
      morceau.className = classe;
      morceau.textContent = texte;
      ligne.append(morceau);
    };
    ajouter("parole-heure", parole.heure);
    if (parole.qui === "rover") {
      ligne.className = "parole parole-rover";
      ajouter("parole-texte", parole.texte);
      zone.append(ligne);
      continue;
    }
    ajouter("parole-texte", "« " + parole.texte + " »");
    if (parole.ordre) {
      ajouter(parole.ordre.startsWith("STOP") ? "parole-ordre stop" : "parole-ordre", "→ " + parole.ordre);
    } else {
      ajouter("parole-ordre aucun", "pas d'ordre");
    }
    if (parole.secondes != null) ajouter("parole-heure", parole.secondes + " s");
    zone.append(ligne);
  }
  if (etaitEnBas) zone.scrollTop = zone.scrollHeight;
}


// La page d'un appareil : état, bouton, caméra
function afficherAppareil() {
  const appareil = APPAREILS.find(a => a.nom === NOM_PAGE);
  if (!appareil) {
    document.getElementById("titre").textContent = "Appareil inconnu : " + NOM_PAGE;
    return;
  }
  document.getElementById("titre").textContent = appareil.nom;
  remplacerSiChange(document.getElementById("fiche"), etatAppareil(appareil) + " " + boutonAppareil(appareil));

  // La caméra : visible seulement quand le programme tourne
  const camera = document.getElementById("camera");
  const allumee = appareil.camera && (appareil.programmeTourne || appareil.envoieDesMessages);
  if (allumee && !camera.getAttribute("src")) camera.src = "/camera?nom=" + encodeURIComponent(appareil.nom);
  if (!allumee && camera.getAttribute("src")) camera.removeAttribute("src");  // reconnecte la vidéo au prochain lancement
  camera.hidden = !allumee;
  const eteinte = document.getElementById("camera-eteinte");
  eteinte.hidden = allumee;
  eteinte.textContent = messageCameraEteinte(appareil);

  if (appareil.schema) afficherSchema(appareil);

  // Pas de caméra (le micro) : à la place, tout le dialogue depuis le lancement du serveur
  if (!appareil.camera) {
    document.getElementById("titre-vue").hidden = true;
    document.getElementById("titre-dialogue").hidden = false;
    eteinte.hidden = true;
    const zone = document.getElementById("dialogue");
    if (zone.hidden) {
      zone.hidden = false;
      lireDialogue();
    }
  }
}


// Atomes : à côté de la caméra, la molécule à construire (un rond par cube), les étapes, et « réussi » à la fin.
// L'état vient de atomes/main.py : { molecule, attendu: [{couleur, atome, affichage}], etapes, reussi, message }
// « affichage » = la couleur du rond (réglée dans COULEURS, en haut de atomes/molecule.py)

function afficherSchema(appareil) {
  document.getElementById("schema").hidden = false;
  document.querySelector(".vue-appareil").classList.add("avec-schema");
  const etat = appareil.etat;
  const dessin = document.getElementById("schema-dessin");
  const etapes = document.getElementById("schema-etapes");
  const message = document.getElementById("schema-message");
  const reussi = document.getElementById("schema-reussi");
  document.getElementById("camera").classList.toggle("camera-reussie", Boolean(etat && etat.reussi));
  dessin.replaceChildren();
  etapes.replaceChildren();
  if (!etat || !etat.attendu) {
    message.textContent = "Lance « " + appareil.nom + " » : la molécule à construire s'affiche ici.";
    reussi.hidden = true;
    return;
  }

  document.getElementById("titre-schema").textContent = "Molécule : " + etat.molecule;
  document.getElementById("schema-reussi-titre").textContent = etat.molecule + " réussi !";
  message.textContent = etat.reussi ? "" : etat.message;
  reussi.hidden = !etat.reussi;

  // Le dessin : O = C = O, chaque rond se remplit de sa couleur quand son étape est validée
  const svg = (balise, attributs, texte) => {
    const element = document.createElementNS("http://www.w3.org/2000/svg", balise);
    for (const [nom, valeur] of Object.entries(attributs)) element.setAttribute(nom, valeur);
    if (texte) element.textContent = texte;
    dessin.append(element);
  };
  const n = etat.attendu.length;
  const xRond = i => 260 * (i + 0.5) / n;
  for (let i = 0; i < n - 1; i++) {  // les liaisons (doubles) entre deux ronds
    const couleur = i + 1 < etat.etapes ? "#5c5" : "#444";
    for (const dy of [-5, 5]) {
      svg("line", { x1: xRond(i) + 30, x2: xRond(i + 1) - 30, y1: 45 + dy, y2: 45 + dy,
                    stroke: couleur, "stroke-width": 3 });
    }
  }
  etat.attendu.forEach((cube, i) => {
    const fait = i < etat.etapes;
    // couleur reçue du programme : on n'accepte qu'un code « #xxxxxx »
    const fond = /^#[0-9a-fA-F]{6}$/.test(cube.affichage || "") ? cube.affichage : "#888888";
    svg("circle", { cx: xRond(i), cy: 45, r: 28, fill: fait ? fond : "none",
                    stroke: fait ? "#ccc" : "#555", "stroke-width": 2,
                    "stroke-dasharray": fait ? "none" : "5 4" });
    svg("text", { x: xRond(i), y: 52, "text-anchor": "middle", "font-size": 20, "font-weight": 600,
                  fill: fait ? "#fff" : "#666", stroke: fait ? "#000" : "none", "stroke-width": 0.6 }, cube.atome);
    svg("text", { x: xRond(i), y: 100, "text-anchor": "middle", "font-size": 12,
                  fill: fait ? "#5c5" : "#777" }, fait ? "✓ " + cube.couleur : cube.couleur);

    // La liste des étapes
    const ligne = document.createElement("li");
    const place = i === 0 ? "à gauche" : i === n - 1 ? "à droite" : "au milieu";
    ligne.textContent = "Cube " + cube.couleur + " " + place + " (" + cube.atome + ")";
    ligne.className = fait ? "fait" : i === etat.etapes ? "en-cours" : "";
    etapes.append(ligne);
  });
}


// Caméra éteinte : pourquoi ? (serveur pas lancé, jamais lancé, ou le programme s'est arrêté sur une erreur)
function messageCameraEteinte(appareil) {
  if (!serveurJoignable) return "Le serveur ne répond pas : lance ./lancer-mac.sh (ou lancer-windows.bat).";
  const journal = (journaux[appareil.nom] || []).map(ligne => ligne.replace(/^\S+\s+/, ""));  // sans l'heure
  const derniere = journal[journal.length - 1] || "";
  if (!derniere.startsWith("✘")) return "Caméra éteinte : clique sur Lancer.";
  // Planté : la ligne d'avant dit pourquoi (caméra refusée, introuvable...)
  return "✘ Le programme s'est arrêté : " + (journal[journal.length - 2] || derniere) + "  (détails dans le journal)";
}


// La page principale : un tableau par chapitre
function afficherTableau() {
  const enLigne = APPAREILS.filter(a => a.connecte).length;
  document.getElementById("resume").textContent = serveurJoignable
    ? enLigne + " / " + APPAREILS.length + " appareils en ligne"
    : "⚠ Le serveur ne répond pas : lance ./lancer-mac.sh (ou lancer-windows.bat), puis recharge la page.";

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
      if (appareil.page) {
        html += '<td><a href="' + appareil.page + '" target="_blank">' + appareil.nom +
                ' <span class="indice">page du visiteur →</span></a></td>';
      } else {
        html += '<td><a href="appareil.html?nom=' + encodeURIComponent(appareil.nom) + '">' + appareil.nom +
                ' <span class="indice">' + (appareil.camera ? "caméra" : "dialogue") + ' et journal →</span></a></td>';
      }
      html += "<td>" + etatAppareil(appareil) + "</td>";
      html += "<td>" + appareil.connexion + "</td>";
      html += "<td>" + boutonAppareil(appareil) + "</td>";
      html += "</tr>";
    }
    html += "</table>";
  }

  remplacerSiChange(document.getElementById("chapitres"), html);
}


afficher();

// En direct seulement si la page est ouverte via le serveur (http://localhost:8000)
if (location.protocol !== "file:") {
  lireEtat();
  lireCameras();
  setInterval(lireEtat, 1000);
  setInterval(lireCameras, 5000);  // un iPhone qui se connecte ou se déconnecte apparaît dans le menu
  setInterval(lireDialogue, 1000);  // ne fait rien hors de la page du micro
}
