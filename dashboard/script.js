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


function alerteIp(appareil) {
  if (appareil.ip !== appareil.ipAttendue) {
    return ' <span class="alerte">IP changée (avant : ' + appareil.ipAttendue + ')</span>';
  }
  return "";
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
  document.getElementById("resume").textContent = enLigne + " / " + APPAREILS.length + " appareils en ligne";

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

    html += "<table><tr><th>Appareil</th><th>État</th><th>IP : port</th><th></th></tr>";

    for (const appareil of APPAREILS) {
      if (appareil.chapitre !== chapitre) continue;

      html += "<tr>";
      html += "<td>" + appareil.nom + "</td>";
      html += "<td>" + etatAppareil(appareil) + "</td>";
      html += '<td class="ip">' + appareil.ip + ":" + appareil.port + alerteIp(appareil) + "</td>";
      html += '<td><button onclick="redemarrer(\'' + appareil.nom + '\')">Redémarrer</button></td>';
      html += "</tr>";
    }

    html += "</table>";
  }

  document.getElementById("chapitres").innerHTML = html;
}


afficher();
