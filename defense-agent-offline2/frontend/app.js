// ==================== Configuration ====================
const API_ROOT = "/api";
const STORAGE_KEY = "defense_agent_chat";
const SESSION_KEY = "defense_agent_session";

// ==================== DOM Elements ====================
const messagesDiv = document.getElementById("messages");
const input = document.getElementById("userInput");
const sendBtn = document.getElementById("sendBtn");
const lastStrategy = document.getElementById("lastStrategy");
const explanation = document.getElementById("explanation");
const flagDiv = document.getElementById("flag");
const typingIndicator = document.getElementById("typingIndicator");
const clearChatBtn = document.getElementById("clearChatBtn");
const themeToggle = document.getElementById("themeToggle");
const emojiBtn = document.getElementById("emojiBtn");
const emojiPicker = document.getElementById("emojiPicker");
const fileBtn = document.getElementById("fileBtn");
const fileInput = document.getElementById("fileInput");
const voiceBtn = document.getElementById("voiceBtn");
const ttsBtn = document.getElementById("ttsBtn");
const languageSelector = document.getElementById("languageSelector");
const adminBtn = document.getElementById("adminBtn");
const adminModal = document.getElementById("adminModal");
const closeAdminModal = document.getElementById("closeAdminModal");

// ==================== State ====================
let conversationId = null;
let currentLanguage = "en";
let isDarkMode = true;
let uploadedFiles = [];
let recognition = null;
let synth = window.speechSynthesis;

// ==================== Translations ====================
const translations = {
  en: {
    placeholder: "Type your message...",
    send: "Send",
    sending: "Sending…",
    clearChat: "Clear Chat",
    typing: "AI is typing...",
    strategy: "Strategy",
    explanation: "Explanation",
    flag: "Flag",
    flagged: "Flagged for review",
    noFlags: "No flags",
    error: "Error",
    networkError: "Network error",
    voiceInput: "Voice input",
    textToSpeech: "Text-to-Speech",
    uploadFile: "Upload file",
    adminDashboard: "Admin Dashboard",
    activeSessions: "Active Sessions",
    systemLogs: "System Logs"
  },
  es: {
    placeholder: "Escribe tu mensaje...",
    send: "Enviar",
    sending: "Enviando…",
    clearChat: "Limpiar Chat",
    typing: "IA está escribiendo...",
    strategy: "Estrategia",
    explanation: "Explicación",
    flag: "Bandera",
    flagged: "Marcado para revisión",
    noFlags: "Sin banderas",
    error: "Error",
    networkError: "Error de red",
    voiceInput: "Entrada de voz",
    textToSpeech: "Texto a Voz",
    uploadFile: "Subir archivo",
    adminDashboard: "Panel de Administración",
    activeSessions: "Sesiones Activas",
    systemLogs: "Registros del Sistema"
  },
  fr: {
    placeholder: "Tapez votre message...",
    send: "Envoyer",
    sending: "Envoi…",
    clearChat: "Effacer le Chat",
    typing: "IA est en train d'écrire...",
    strategy: "Stratégie",
    explanation: "Explication",
    flag: "Drapeau",
    flagged: "Marqué pour révision",
    noFlags: "Aucun drapeau",
    error: "Erreur",
    networkError: "Erreur réseau",
    voiceInput: "Entrée vocale",
    textToSpeech: "Synthèse Vocale",
    uploadFile: "Télécharger un fichier",
    adminDashboard: "Tableau de Bord Admin",
    activeSessions: "Sessions Actives",
    systemLogs: "Journaux Système"
  }
};

// ==================== Initialization ====================
function init() {
  loadSettings();
  loadChatHistory();
  initVoiceRecognition();
  initEmojiPicker();
  setupEventListeners();
  trackSession();
  updateUI();
}

function loadSettings() {
  const saved = localStorage.getItem("defense_agent_settings");
  if (saved) {
    const settings = JSON.parse(saved);
    currentLanguage = settings.language || "en";
    isDarkMode = settings.darkMode !== false;
    languageSelector.value = currentLanguage;
    document.body.classList.toggle("light-mode", !isDarkMode);
    themeToggle.textContent = isDarkMode ? "🌙" : "☀️";
  }
}

function saveSettings() {
  localStorage.setItem("defense_agent_settings", JSON.stringify({
    language: currentLanguage,
    darkMode: isDarkMode
  }));
}

function loadChatHistory() {
  const saved = localStorage.getItem(STORAGE_KEY);
  if (saved) {
    try {
      const data = JSON.parse(saved);
      if (data.messages && data.messages.length > 0) {
        data.messages.forEach(msg => {
          appendMessage(msg.role, msg.content, false, msg.avatar);
        });
        conversationId = data.conversationId;
      }
    } catch (e) {
      console.error("Error loading chat history:", e);
    }
  }
}

function saveChatHistory() {
  const messages = Array.from(messagesDiv.children)
    .filter(el => el.classList.contains("message"))
    .map(el => ({
      role: el.classList.contains("user") ? "user" : "agent",
      content: el.querySelector(".message-content")?.textContent || el.textContent,
      avatar: el.querySelector(".avatar")?.textContent || ""
    }));
  
  localStorage.setItem(STORAGE_KEY, JSON.stringify({
    messages,
    conversationId,
    timestamp: Date.now()
  }));
}

// ==================== Message Functions ====================
function appendMessage(role, text, animate = true, avatarText = null) {
  const el = document.createElement("div");
  el.className = `message ${role}`;
  
  // Avatar
  const avatar = document.createElement("div");
  avatar.className = `avatar ${role}`;
  avatar.textContent = avatarText || (role === "user" ? "U" : "AI");
  el.appendChild(avatar);
  
  // Content
  const content = document.createElement("div");
  content.className = "message-content";
  content.textContent = text;
  el.appendChild(content);
  
  if (animate) {
    el.style.opacity = "0";
    messagesDiv.appendChild(el);
    setTimeout(() => {
      el.style.transition = "opacity 0.3s";
      el.style.opacity = "1";
    }, 10);
  } else {
    messagesDiv.appendChild(el);
  }
  
  messagesDiv.scrollTop = messagesDiv.scrollHeight;
  saveChatHistory();
}

function showTypingIndicator() {
  typingIndicator.style.display = "flex";
  messagesDiv.scrollTop = messagesDiv.scrollHeight;
}

function hideTypingIndicator() {
  typingIndicator.style.display = "none";
}

// ==================== Chat Functions ====================
async function sendMessage(text) {
  if (!text.trim() || sendBtn.disabled || window.pendingRequest) return;
  
  appendMessage("user", text);
  input.value = "";
  sendBtn.disabled = true;
  sendBtn.textContent = translations[currentLanguage].sending;
  showTypingIndicator();
  
  try {
    window.pendingRequest = true;
    const res = await fetch(API_ROOT + "/chat", {
      method: "POST",
      headers: {"Content-Type": "application/json"},
      body: JSON.stringify({ 
        conversation_id: conversationId, 
        user_text: text,
        language: currentLanguage
      })
    });
    
    if (!res.ok) {
      appendMessage("agent", `${translations[currentLanguage].error}: ${res.statusText}`);
      return;
    }
    
    const data = await res.json();
    hideTypingIndicator();
    appendMessage("agent", data.reply);
    
    lastStrategy.textContent = `${translations[currentLanguage].strategy}: ${data.defense_strategy}`;
    explanation.textContent = data.explanation || "—";
    flagDiv.textContent = data.flagged ? translations[currentLanguage].flagged : translations[currentLanguage].noFlags;
    
    if (data.conversation_id) {
      conversationId = data.conversation_id;
    }
    
    // Auto TTS if enabled
    if (localStorage.getItem("autoTTS") === "true") {
      speakText(data.reply);
    }
    
    logActivity("message_sent", { text, response: data.reply });
  } catch (e) {
    hideTypingIndicator();
    appendMessage("agent", `${translations[currentLanguage].networkError}: ${e.message}`);
    logActivity("error", { error: e.message });
  } finally {
    window.pendingRequest = false;
    sendBtn.disabled = false;
    sendBtn.textContent = translations[currentLanguage].send;
  }
}

// ==================== Voice Features ====================
function initVoiceRecognition() {
  if ('webkitSpeechRecognition' in window || 'SpeechRecognition' in window) {
    const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
    recognition = new SpeechRecognition();
    recognition.continuous = false;
    recognition.interimResults = false;
    recognition.lang = currentLanguage === "en" ? "en-US" : currentLanguage === "es" ? "es-ES" : "fr-FR";
    
    recognition.onresult = (event) => {
      const transcript = event.results[0][0].transcript;
      input.value = transcript;
      sendMessage(transcript);
    };
    
    recognition.onerror = (event) => {
      console.error("Speech recognition error:", event.error);
      voiceBtn.classList.remove("recording");
    };
    
    recognition.onend = () => {
      voiceBtn.classList.remove("recording");
    };
  } else {
    voiceBtn.style.display = "none";
  }
}

function startVoiceInput() {
  if (!recognition) return;
  
  if (recognition.running) {
    recognition.stop();
    voiceBtn.classList.remove("recording");
  } else {
    recognition.lang = currentLanguage === "en" ? "en-US" : currentLanguage === "es" ? "es-ES" : "fr-FR";
    recognition.start();
    voiceBtn.classList.add("recording");
  }
}

function speakText(text) {
  if (!synth) return;
  
  const utterance = new SpeechSynthesisUtterance(text);
  utterance.lang = currentLanguage === "en" ? "en-US" : currentLanguage === "es" ? "es-ES" : "fr-FR";
  utterance.rate = 0.9;
  utterance.pitch = 1;
  utterance.volume = 1;
  
  synth.speak(utterance);
}

// ==================== Emoji Picker ====================
function initEmojiPicker() {
  const emojis = ["😀", "😃", "😄", "😁", "😆", "😅", "😂", "🤣", "😊", "😇", "🙂", "🙃", "😉", "😌", "😍", "🥰", "😘", "😗", "😙", "😚", "😋", "😛", "😝", "😜", "🤪", "🤨", "🧐", "🤓", "😎", "🤩", "🥳", "😏", "😒", "😞", "😔", "😟", "😕", "🙁", "☹️", "😣", "😖", "😫", "😩", "🥺", "😢", "😭", "😤", "😠", "😡", "🤬", "🤯", "😳", "🥵", "🥶", "😱", "😨", "😰", "😥", "😓", "🤗", "🤔", "🤭", "🤫", "🤥", "😶", "😐", "😑", "😬", "🙄", "😯", "😦", "😧", "😮", "😲", "🥱", "😴", "🤤", "😪", "😵", "🤐", "🥴", "🤢", "🤮", "🤧", "😷", "🤒", "🤕", "🤑", "🤠"];
  
  emojis.forEach(emoji => {
    const span = document.createElement("span");
    span.textContent = emoji;
    span.onclick = () => {
      input.value += emoji;
      emojiPicker.style.display = "none";
      input.focus();
    };
    emojiPicker.appendChild(span);
  });
}

// ==================== File Upload ====================
function handleFileUpload(files) {
  Array.from(files).forEach(file => {
    uploadedFiles.push(file);
    const fileTag = document.createElement("span");
    fileTag.className = "file-uploaded";
    fileTag.textContent = `📎 ${file.name}`;
    fileTag.onclick = () => {
      uploadedFiles = uploadedFiles.filter(f => f !== file);
      fileTag.remove();
    };
    input.parentElement.insertBefore(fileTag, input);
  });
  
  // Note: In a real implementation, you'd upload files to the server
  console.log("Files uploaded:", uploadedFiles.map(f => f.name));
}

// ==================== UI Features ====================
function clearChat() {
  if (confirm("Are you sure you want to clear the chat?")) {
    messagesDiv.innerHTML = "";
    conversationId = null;
    localStorage.removeItem(STORAGE_KEY);
    logActivity("chat_cleared", {});
  }
}

function toggleTheme() {
  isDarkMode = !isDarkMode;
  document.body.classList.toggle("light-mode", !isDarkMode);
  themeToggle.textContent = isDarkMode ? "🌙" : "☀️";
  saveSettings();
}

function updateUI() {
  input.placeholder = translations[currentLanguage].placeholder;
  sendBtn.textContent = translations[currentLanguage].send;
  clearChatBtn.textContent = translations[currentLanguage].clearChat;
  typingIndicator.querySelector(".typing-text").textContent = translations[currentLanguage].typing;
}

// ==================== Admin Features ====================
function trackSession() {
  let session = JSON.parse(sessionStorage.getItem(SESSION_KEY) || "{}");
  if (!session.id) {
    session.id = Date.now().toString();
    session.startTime = new Date().toISOString();
    session.actions = [];
  }
  session.lastActivity = new Date().toISOString();
  sessionStorage.setItem(SESSION_KEY, JSON.stringify(session));
}

function logActivity(type, data) {
  let session = JSON.parse(sessionStorage.getItem(SESSION_KEY) || "{}");
  if (!session.actions) session.actions = [];
  session.actions.push({
    type,
    data,
    timestamp: new Date().toISOString()
  });
  sessionStorage.setItem(SESSION_KEY, JSON.stringify(session));
  
  // Also save to localStorage for admin dashboard
  let logs = JSON.parse(localStorage.getItem("defense_agent_logs") || "[]");
  logs.push({
    sessionId: session.id,
    type,
    data,
    timestamp: new Date().toISOString()
  });
  // Keep only last 1000 logs
  if (logs.length > 1000) logs = logs.slice(-1000);
  localStorage.setItem("defense_agent_logs", JSON.stringify(logs));
}

function showAdminDashboard() {
  adminModal.style.display = "flex";
  loadAdminData();
}

function hideAdminDashboard() {
  adminModal.style.display = "none";
}

function loadAdminData() {
  // Load sessions
  const sessions = [];
  for (let i = 0; i < sessionStorage.length; i++) {
    const key = sessionStorage.key(i);
    if (key.startsWith("defense_agent_session")) {
      try {
        const session = JSON.parse(sessionStorage.getItem(key));
        sessions.push(session);
      } catch (e) {}
    }
  }
  
  const sessionsList = document.getElementById("sessionsList");
  sessionsList.innerHTML = sessions.length > 0 
    ? sessions.map(s => `
        <div style="padding: 12px; margin: 8px 0; background: rgba(255,255,255,0.05); border-radius: 6px;">
          <strong>Session ${s.id}</strong><br>
          <small>Started: ${new Date(s.startTime).toLocaleString()}</small><br>
          <small>Last Activity: ${new Date(s.lastActivity).toLocaleString()}</small><br>
          <small>Actions: ${s.actions?.length || 0}</small>
        </div>
      `).join("")
    : "<p>No active sessions</p>";
  
  // Load logs
  const logs = JSON.parse(localStorage.getItem("defense_agent_logs") || "[]");
  const logsList = document.getElementById("logsList");
  logsList.innerHTML = logs.slice(-50).reverse().map(log => `
    <div style="padding: 8px; margin: 4px 0; background: rgba(255,255,255,0.03); border-radius: 4px; font-size: 12px;">
      <strong>${log.type}</strong> - ${new Date(log.timestamp).toLocaleString()}<br>
      <small>${JSON.stringify(log.data)}</small>
    </div>
  `).join("") || "<p>No logs available</p>";
}

// ==================== Event Listeners ====================
function setupEventListeners() {
  // Send button
  sendBtn.onclick = () => {
    const txt = input.value.trim();
    if (txt) sendMessage(txt);
  };
  
  // Enter key
  input.onkeypress = (e) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      const txt = input.value.trim();
      if (txt) sendMessage(txt);
    }
  };
  
  // Clear chat
  clearChatBtn.onclick = clearChat;
  
  // Theme toggle
  themeToggle.onclick = toggleTheme;
  
  // Emoji picker
  emojiBtn.onclick = () => {
    emojiPicker.style.display = emojiPicker.style.display === "none" ? "grid" : "none";
  };
  
  // File upload
  fileBtn.onclick = () => fileInput.click();
  fileInput.onchange = (e) => handleFileUpload(e.target.files);
  
  // Voice input
  voiceBtn.onclick = startVoiceInput;
  
  // Text-to-Speech
  ttsBtn.onclick = () => {
    const lastMessage = messagesDiv.querySelector(".message.agent:last-child .message-content");
    if (lastMessage) {
      speakText(lastMessage.textContent);
    }
  };
  
  // Language selector
  languageSelector.onchange = (e) => {
    currentLanguage = e.target.value;
    saveSettings();
    updateUI();
    if (recognition) {
      recognition.lang = currentLanguage === "en" ? "en-US" : currentLanguage === "es" ? "es-ES" : "fr-FR";
    }
  };
  
  // Admin dashboard
  adminBtn.onclick = showAdminDashboard;
  closeAdminModal.onclick = hideAdminDashboard;
  adminModal.onclick = (e) => {
    if (e.target === adminModal) hideAdminDashboard();
  };
  
  // Tab switching
  document.querySelectorAll(".tab-btn").forEach(btn => {
    btn.onclick = () => {
      document.querySelectorAll(".tab-btn").forEach(b => b.classList.remove("active"));
      document.querySelectorAll(".tab-content").forEach(c => c.classList.remove("active"));
      btn.classList.add("active");
      document.getElementById(btn.dataset.tab + "Tab").classList.add("active");
    };
  });
  
  // Click outside emoji picker to close
  document.addEventListener("click", (e) => {
    if (!emojiPicker.contains(e.target) && e.target !== emojiBtn) {
      emojiPicker.style.display = "none";
    }
  });
}

// ==================== Initialize ====================
init();
