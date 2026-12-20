
const box = document.getElementById("events");
const status = document.getElementById("status");
const filters = document.getElementById("filters");

let events = [];
let selected = "Tutti";

async function load() {
  status.textContent = "Caricamento del palinsesto...";
  box.replaceChildren();

  try {
    const response = await fetch(
      "./palinsesto.json?t=" + Date.now(),
      { cache: "no-store" }
    );

    if (!response.ok) {
      throw new Error("Palinsesto non disponibile");
    }

    const data = await response.json();

    if (data.date !== new Date().toLocaleDateString(
      "sv-SE",
      { timeZone: "Europe/Rome" }
    )) {
      throw new Error("Il calendario non è aggiornato a oggi");
    }

    events = Array.isArray(data.events) ? data.events : [];

    document.getElementById("today").textContent =
      new Date(data.date + "T12:00:00")
        .toLocaleDateString("it-IT", {
          weekday: "long",
          day: "numeric",
          month: "long",
          year: "numeric"
        });

    status.textContent =
      events.length + " eventi disponibili oggi";

    document.getElementById("updated").textContent =
      "Ultimo aggiornamento: " +
      new Date(data.updated).toLocaleString("it-IT");

    drawFilters();
    drawEvents();

  } catch (error) {
    status.textContent =
      "Palinsesto non ancora disponibile. Riprova più tardi.";

    console.error(error);
  }
}

function drawFilters() {
  const sports = [
    "Tutti",
    ...new Set(events.map(e => e.sport))
  ];

  filters.replaceChildren();

  sports.forEach(sport => {
    const button = document.createElement("button");

    button.textContent = sport;
    button.className =
      selected === sport ? "active" : "";

    button.addEventListener("click", () => {
      selected = sport;
      drawFilters();
      drawEvents();
    });

    filters.appendChild(button);
  });
}

function drawEvents() {
  box.replaceChildren();

  const visible = events
    .filter(e =>
      selected === "Tutti" || e.sport === selected
    )
    .sort((a, b) => a.time.localeCompare(b.time));

  if (!visible.length) {
    box.textContent = "Nessun evento disponibile.";
    return;
  }

  visible.forEach(event => {
    const card = document.createElement("article");
    card.className = "event";

    const time = document.createElement("div");
    time.className = "time";
    time.textContent = event.time || "--:--";

    const details = document.createElement("div");

    const title = document.createElement("div");
    title.className = "event-title";
    title.textContent = event.title;

    const sport = document.createElement("div");
    sport.className = "sport";
    sport.textContent = event.sport;

    const channel = document.createElement("div");
    channel.className = "channel";
    channel.textContent =
      "📺 " + (event.channels || "Canale non indicato");

    details.append(title, sport, channel);

    if (event.url) {
      const link = document.createElement("a");
      link.href = event.url;
      link.target = "_blank";
      link.rel = "noopener";
      link.textContent = "Dettagli evento";
      details.appendChild(link);
    }

    card.append(time, details);
    box.appendChild(card);
  });
}

document.getElementById("refresh")
  .addEventListener("click", load);

load();

setInterval(load, 30 * 60 * 1000);

