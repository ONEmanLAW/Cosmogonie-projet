// Chapitres éteints depuis le dashboard
const chapitresEteints = [];


function etatAppareil(appareil) {
  if (chapitresEteints.includes(appareil.chapitre)) {
    return '<span class="desactive">désactivé</span>';
  }
  if (!appareil.connecte) {
    return '<span class="hors-ligne">● hors ligne</span>';
  }
  return '<span class="en-ligne">● en ligne</span>';
}


// Affiche une valeur en rouge si elle n'est pas celle du serveur
function comparer(valeur, valeurDuServeur) {
  if (valeur === valeurDuServeur) {
    return '<span class="bon">' + valeur + "</span>";
  }
  return '<span class="mauvais">' + valeur + "</span>";
}


function redemarrer(nom) {
  // Pour l'instant on fait semblant. Plus tard : envoyer la commande à l'appareil.
  alert("Redémarrage de " + nom);
}


function allumerOuEteindre(chapitre) {
  if (chapitresEteints.includes(chapitre)) {
    chapitresEteints.splice(chapitresEteints.indexOf(chapitre), 1);
  } else {
    chapitresEteints.push(chapitre);
  }
  afficher();
}


function afficher() {
  const enLigne = APPAREILS.filter(a => a.connecte).length;
  const surLeBonServeur = APPAREILS.filter(a => a.serveurIp === SERVEUR.ip && a.serveurPort === SERVEUR.port).length;

  document.getElementById("serveur").innerHTML =
    'Serveur : <span class="ip">' + SERVEUR.ip + '</span> port <span class="port">' + SERVEUR.port + "</span>";

  document.getElementById("resume").innerHTML =
    enLigne + " / " + APPAREILS.length + " appareils en ligne<br>" +
    comparer(surLeBonServeur, APPAREILS.length) + " / " + APPAREILS.length + " appareils sur le bon serveur";

  let html = "";

  for (const chapitre of CHAPITRES) {
    const eteint = chapitresEteints.includes(chapitre);

    html += "<h2>" + chapitre;
    if (eteint) {
      html += ' <button class="bouton-activer" onclick="allumerOuEteindre(\'' + chapitre + '\')">Activer</button>';
    } else {
      html += ' <button class="bouton-desactiver" onclick="allumerOuEteindre(\'' + chapitre + '\')">Désactiver</button>';
    }
    html += "</h2>";

    html += "<table><tr><th>Appareil</th><th>État</th><th>IP du serveur</th><th>Port du serveur</th><th></th></tr>";

    for (const appareil of APPAREILS) {
      if (appareil.chapitre !== chapitre) continue;

      html += "<tr>";
      html += "<td>" + appareil.nom + "</td>";
      html += "<td>" + etatAppareil(appareil) + "</td>";
      html += '<td class="ip">' + comparer(appareil.serveurIp, SERVEUR.ip) + "</td>";
      html += '<td class="port">' + comparer(appareil.serveurPort, SERVEUR.port) + "</td>";
      html += '<td><button onclick="redemarrer(\'' + appareil.nom + '\')">Redémarrer</button></td>';
      html += "</tr>";
    }

    html += "</table>";
  }

  document.getElementById("chapitres").innerHTML = html;
}


afficher();
