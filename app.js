(() => {
  "use strict";

  const tg = window.Telegram?.WebApp;
  if (tg) {
    tg.ready();
    tg.expand();
  }

  // Имена совпадают с 21 начальными записями в SQLite-базе бота.
  const NAMES = [
    { name: "Александр", gender: "мужское" },
    { name: "Алексей", gender: "мужское" },
    { name: "Андрей", gender: "мужское" },
    { name: "Артём", gender: "мужское" },
    { name: "Даниил", gender: "мужское" },
    { name: "Дмитрий", gender: "мужское" },
    { name: "Иван", gender: "мужское" },
    { name: "Максим", gender: "мужское" },
    { name: "Михаил", gender: "мужское" },
    { name: "Никита", gender: "мужское" },
    { name: "Сергей", gender: "мужское" },
    { name: "Анна", gender: "женское" },
    { name: "Алиса", gender: "женское" },
    { name: "Анастасия", gender: "женское" },
    { name: "Виктория", gender: "женское" },
    { name: "Дарья", gender: "женское" },
    { name: "Екатерина", gender: "женское" },
    { name: "Елена", gender: "женское" },
    { name: "Мария", gender: "женское" },
    { name: "Полина", gender: "женское" },
    { name: "София", gender: "женское" }
  ];

  const ALIASES = {
    "саша": "Александр", "шура": "Александр",
    "леша": "Алексей", "алеша": "Алексей",
    "андрюша": "Андрей", "тема": "Артём", "даня": "Даниил",
    "дима": "Дмитрий", "ваня": "Иван", "макс": "Максим",
    "миша": "Михаил", "ник": "Никита", "сережа": "Сергей",
    "аня": "Анна", "настя": "Анастасия", "вика": "Виктория",
    "даша": "Дарья", "катя": "Екатерина", "лена": "Елена",
    "маша": "Мария", "поля": "Полина", "соня": "София", "софья": "София"
  };
  const normalize = (value) => value.trim().toLocaleLowerCase("ru").replace(/ё/g, "е");
  const $ = (id) => document.getElementById(id);
  const input = $("nameInput");
  const grid = $("nameGrid");
  const selectedCard = $("selectedCard");
  const selectedTitle = $("selectedTitle");
  const selectedDescription = $("selectedDescription");
  const toast = $("toast");
  let selectedName = "";
  let pendingPayload = null;
  let activeGender = "мужское";
  let toastTimer = null;

  function showToast(message) {
    toast.textContent = message;
    toast.classList.add("visible");
    window.clearTimeout(toastTimer);
    toastTimer = window.setTimeout(() => toast.classList.remove("visible"), 2800);
  }

  function setPending(payload, title, description) {
    pendingPayload = payload;
    selectedName = payload.action === "lookup" ? payload.name : "";
    selectedTitle.textContent = title;
    selectedDescription.textContent = description;
    selectedCard.hidden = false;
    selectedCard.scrollIntoView({ behavior: "smooth", block: "nearest" });
    if (tg) {
      tg.MainButton.setText("Отправить в чат");
      tg.MainButton.show();
    } else {
      $("sendButton").style.display = "block";
      showToast("Открой эту страницу через Telegram-бота, чтобы отправить сообщение в чат.");
    }
  }

  function selectName(name) {
    const cleaned = normalize(name);
    const canonicalName = ALIASES[cleaned] || NAMES.find((item) => normalize(item.name) === cleaned)?.name;
    const found = NAMES.find((item) => item.name === canonicalName);
    if (!found) {
      showToast("Выбери одно из 21 имён справочника или проверь написание.");
      return;
    }
    input.value = found.name;
    setPending(
      { action: "lookup", name: found.name },
      found.name,
      "Имя выбрано. Нажми «Отправить в чат» — бот пришлёт происхождение, значение, краткие формы и описание."
    );
    renderNames();
  }

  function renderNames() {
    grid.replaceChildren();
    NAMES.filter((item) => item.gender === activeGender).forEach((item) => {
      const button = document.createElement("button");
      button.type = "button";
      button.className = "name-chip" + (item.name === selectedName ? " selected" : "");
      button.textContent = item.name;
      button.addEventListener("click", () => selectName(item.name));
      grid.appendChild(button);
    });
    document.querySelectorAll("[data-gender]").forEach((button) => {
      const active = button.dataset.gender === activeGender;
      button.classList.toggle("active", active);
      button.setAttribute("aria-pressed", String(active));
    });
  }

  function sendToTelegram() {
    if (!pendingPayload) {
      showToast("Сначала выбери действие или имя.");
      return;
    }
    if (!tg || typeof tg.sendData !== "function") {
      showToast("Отправка доступна только при запуске мини-приложения внутри Telegram.");
      return;
    }
    tg.sendData(JSON.stringify(pendingPayload));
  }

  document.querySelectorAll("[data-gender]").forEach((button) => {
    button.addEventListener("click", () => {
      activeGender = button.dataset.gender;
      renderNames();
    });
  });

  $("searchButton").addEventListener("click", () => selectName(input.value));
  input.addEventListener("keydown", (event) => {
    if (event.key === "Enter") selectName(input.value);
  });

  $("randomButton").addEventListener("click", () => {
    setPending(
      { action: "random_name" },
      "Случайное имя",
      "Бот случайным образом выберет одно из 21 имён из SQLite-справочника и отправит полную карточку в чат."
    );
  });
  $("historyButton").addEventListener("click", () => {
    setPending(
      { action: "history" },
      "История имён",
      "Бот отправит в чат короткий материал о происхождении и развитии личных имён."
    );
  });
  $("aboutButton").addEventListener("click", () => {
    setPending(
      { action: "about" },
      "О проекте",
      "Бот отправит в чат описание справочника и принципов трактовки значений имён."
    );
  });
  $("sendButton").addEventListener("click", sendToTelegram);

  if (tg) {
    tg.MainButton.onClick(sendToTelegram);
    tg.MainButton.hide();
    tg.BackButton.onClick(() => {
      selectedCard.hidden = true;
      pendingPayload = null;
      tg.MainButton.hide();
    });
  } else {
    $("sendButton").style.display = "block";
  }

  const datalist = $("nameOptions");
  NAMES.forEach((item) => {
    const option = document.createElement("option");
    option.value = item.name;
    datalist.appendChild(option);
  });
  renderNames();
})();
