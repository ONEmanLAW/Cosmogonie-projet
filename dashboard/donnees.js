// Fausses données pour l'aperçu.
// Plus tard, elles viendront des vrais appareils.

// Le serveur central : tous les appareils doivent être connectés à CETTE adresse
const SERVEUR = { ip: "192.168.1.10", port: 1883 };

const CHAPITRES = ["Intro", "Chapitre 1", "Chapitre 2", "Chapitre 3", "Conclusion"];

// serveurIp / serveurPort : le serveur auquel l'appareil est connecté
// connecte                : est-ce qu'il répond en ce moment
const APPAREILS = [
  { nom: "Anneau LED",      chapitre: "Intro",      serveurIp: "192.168.1.10", serveurPort: 1883, connecte: true },
  { nom: "Module son",      chapitre: "Intro",      serveurIp: "192.168.1.10", serveurPort: 1883, connecte: true },
  { nom: "Sphero Alpha",    chapitre: "Chapitre 1", serveurIp: "192.168.1.10", serveurPort: 1883, connecte: true },
  { nom: "Sphero Beta",     chapitre: "Chapitre 1", serveurIp: "192.168.1.12", serveurPort: 1883, connecte: true },
  { nom: "Rover",           chapitre: "Chapitre 2", serveurIp: "192.168.1.10", serveurPort: 8080, connecte: true },
  { nom: "Machine à fumée", chapitre: "Chapitre 2", serveurIp: "192.168.1.10", serveurPort: 1883, connecte: true },
  { nom: "Ciel étoilé",     chapitre: "Chapitre 3", serveurIp: "192.168.1.10", serveurPort: 1883, connecte: false },
  { nom: "Bandeau final",   chapitre: "Conclusion", serveurIp: "192.168.1.10", serveurPort: 1883, connecte: true },
];
