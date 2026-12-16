// Les appareils du projet. Leur état arrive en direct via dashboard/serveur.py.
// Pour ajouter un appareil : une ligne ici (même nom que celui que son programme envoie).

const CHAPITRES = ["Intro", "Chapitre 1", "Chapitre 2", "Chapitre 3", "Conclusion"];

// schema: true = à côté de la caméra, le schéma de la molécule à construire (Atomes)
// page: "/parabole/" = l'interaction est une page web (pas de programme à lancer) : bouton « Ouvrir »
const APPAREILS = [
  { nom: "Atomes", chapitre: "Chapitre 1", connexion: "Caméra de l'ordi", camera: true, schema: true },
  { nom: "Parabole", chapitre: "Chapitre 1", connexion: "Clavier + casque (navigateur)", page: "/parabole/" },
  { nom: "Rover", chapitre: "Chapitre 2", connexion: "Bluetooth (relié au PC)", camera: true },
  { nom: "Micro", chapitre: "Chapitre 2", connexion: "Micro du Mac (pour l'instant)", camera: false },
];
