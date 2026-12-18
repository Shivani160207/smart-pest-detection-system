/* ==========================================
   PlantCare AI - Chatbot Controller
   Markdown + Voice + Secure Rendering
========================================== */

document.addEventListener("DOMContentLoaded", () => {

    const chatMessages = document.getElementById("chatMessages");
    const chatInput = document.getElementById("chatInput");
    const sendButton = document.getElementById("sendMessage");

    const languageSelector =
        document.querySelector("[data-voice-language]");

    const voiceOutput =
        document.getElementById("enableVoiceOutput");

    if (!chatMessages || !chatInput || !sendButton) {
        console.error("PlantCare chatbot elements not found.");
        return;
    }

    let isSending = false;
    let activeTtsAudio = null;
    let activeTtsAudioUrl = null;
    let activeTtsBotElement = null;
    let ttsRequestId = 0;

    // =====================================
    // PERSIST CHAT CONVERSATION PER USER
    // =====================================

    const widget = document.getElementById("plantcare-chat-widget");

    const currentUserId = widget?.dataset.userId || "guest";

    const conversationKey =
        "plantcare_chat_" + currentUserId;

    const languageKey =
        "plantcare_language_" + currentUserId;

    const voiceKey =
        "plantcare_voice_" + currentUserId;

    function saveConversation() {

        const messages = [];

        chatMessages.querySelectorAll(".chat-message").forEach(element => {

            if (
                element.dataset.rawMessage &&
                element.dataset.sender
            ) {
                messages.push({
                    message: element.dataset.rawMessage,
                    sender: element.dataset.sender
                });
            }

        });

        try {
            sessionStorage.setItem(
                conversationKey,
                JSON.stringify(messages.slice(-50))
            );
        } catch (error) {
            console.error("Unable to save conversation:", error);
        }
    }

    function restoreConversation() {

        try {

            const saved = sessionStorage.getItem(conversationKey);

            if (!saved) return;

            const messages = JSON.parse(saved);

            if (!Array.isArray(messages) || messages.length === 0) {
                return;
            }

            chatMessages.innerHTML = "";

            messages.forEach(item => {

                if (
                    typeof item.message === "string" &&
                    ["user", "bot"].includes(item.sender)
                ) {
                    addMessage(item.message, item.sender);
                }

            });

            chatMessages.scrollTop = chatMessages.scrollHeight;

        } catch (error) {
            console.error("Unable to restore conversation:", error);
        }
    }

    // Restore language and voice settings
    if (languageSelector) {

        const savedLanguage = sessionStorage.getItem(languageKey);

        if (savedLanguage) {
            languageSelector.value = savedLanguage;
        }

        languageSelector.addEventListener("change", () => {
            sessionStorage.setItem(languageKey, languageSelector.value);
        });
    }

    if (voiceOutput) {

        voiceOutput.checked =
            sessionStorage.getItem(voiceKey) === "true";

        voiceOutput.addEventListener("change", () => {
            sessionStorage.setItem(
                voiceKey,
                String(voiceOutput.checked)
            );
        });
    }


    // Floating chatbot window controls
    const chatPopup = document.getElementById("plantcare-chat-popup");
    const chatLauncher = document.getElementById("plantcare-chat-launcher");

    const maximizeButton = document.querySelector("[data-chat-maximize]");
    const minimizeButton = document.querySelector("[data-chat-minimize]");
    const closeButton = document.querySelector("[data-chat-close]");

    function openChat() {
        if (!chatPopup) return;

        chatPopup.classList.add("pc-open");
        chatPopup.setAttribute("aria-hidden", "false");

        chatLauncher?.setAttribute("aria-expanded", "true");

        localStorage.setItem("plantcareChatOpen", "true");

        chatInput.focus();
    }

    function minimizeChat() {
        if (!chatPopup) return;

        chatPopup.classList.remove("pc-open", "pc-maximized");
        chatPopup.setAttribute("aria-hidden", "true");

        localStorage.setItem("plantcareChatOpen", "false");
    }

    chatLauncher?.addEventListener("click", openChat);

    minimizeButton?.addEventListener("click", minimizeChat);
    closeButton?.addEventListener("click", minimizeChat);

    maximizeButton?.addEventListener("click", () => {
        if (!chatPopup) return;

        chatPopup.classList.toggle("pc-maximized");
    });

    // Restore the popup state after page navigation.
    if (chatPopup && localStorage.getItem("plantcareChatOpen") === "true") {
        openChat();
    }


    // Convert Markdown into safe HTML.
    function renderMarkdown(message) {

        if (typeof marked === "undefined" ||
            typeof DOMPurify === "undefined") {

            return null;
        }

        const rawHTML = marked.parse(message, {
            breaks: true,
            gfm: true
        });

        return DOMPurify.sanitize(rawHTML);
    }

    // Convert Markdown into plain text for voice output.
    function markdownToPlainText(message) {

        const html = renderMarkdown(message);

        if (!html) {
            return message.replace(/[*_`#]/g, "");
        }

        const temporaryElement = document.createElement("div");
        temporaryElement.innerHTML = html;

        return temporaryElement.textContent || "";
    }

    function addMessage(message, sender) {

        const messageElement = document.createElement("div");

        messageElement.className =
            `chat-message ${sender}-message`;
        messageElement.dataset.rawMessage = message;
        messageElement.dataset.sender = sender;

        const label = document.createElement("strong");

        label.textContent =
            sender === "user"
                ? "You"
                : "🌱 PlantCare AI";

        const content = document.createElement("div");
        content.className = "chat-message-content";

        if (sender === "bot") {

            const formattedHTML = renderMarkdown(message);

            if (formattedHTML !== null) {
                content.innerHTML = formattedHTML;
            } else {
                content.textContent = message;
            }

        } else {

            // Never interpret user messages as HTML.
            content.textContent = message;
        }

        messageElement.appendChild(label);
        messageElement.appendChild(content);

        // Give every AI response its own read-aloud control.
        if (sender === "bot") {
            const speakerButton = document.createElement("button");
            speakerButton.type = "button";
            speakerButton.className = "pc-message-speaker";
            speakerButton.dataset.chatSpeak = "true";
            speakerButton.setAttribute("aria-label", "Read this answer aloud");
            speakerButton.title = "Read this answer aloud";
            speakerButton.innerHTML = '<span aria-hidden="true">🔊</span><span class="pc-speaker-label">Listen</span>';
            messageElement.appendChild(speakerButton);
        }

        chatMessages.appendChild(messageElement);

        chatMessages.scrollTop = chatMessages.scrollHeight;
        saveConversation();
        return messageElement;
    }

    function showTyping() {

        const element = document.createElement("div");

        element.className = "chat-message bot-message";
        element.id = "chatTyping";

        element.textContent = "🌱 PlantCare AI is thinking...";

        chatMessages.appendChild(element);

        chatMessages.scrollTop = chatMessages.scrollHeight;
    }

    function removeTyping() {
        document.getElementById("chatTyping")?.remove();
    }

    function setStatus(message) {

        const status =
            document.querySelector("[data-voice-status]");

        if (status) {
            status.textContent = message;
        }
    }

    function setSpeakerButtonState(botElement, state) {
        const button = botElement?.querySelector("[data-chat-speak]");
        if (!button) return;

        const label = button.querySelector(".pc-speaker-label");
        const icon = button.querySelector("[aria-hidden='true']");

        if (state === "speaking") {
            if (icon) icon.textContent = "⏸";
            if (label) label.textContent = "Stop";
            button.setAttribute("aria-label", "Stop reading this answer");
            button.title = "Stop reading this answer";
            button.classList.add("is-speaking");
        } else {
            if (icon) icon.textContent = "🔊";
            if (label) label.textContent = "Listen";
            button.setAttribute("aria-label", "Read this answer aloud");
            button.title = "Read this answer aloud";
            button.classList.remove("is-speaking");
        }
    }

    function stopActiveTts(updateStatus = true) {
        // Invalidate any audio request that is still being generated.
        ttsRequestId++;

        if ("speechSynthesis" in window) {
            window.speechSynthesis.cancel();
        }

        if (activeTtsAudio) {
            activeTtsAudio.pause();
            activeTtsAudio.currentTime = 0;
            activeTtsAudio.onended = null;
            activeTtsAudio.onerror = null;
            activeTtsAudio.src = "";
            activeTtsAudio = null;
        }

        if (activeTtsAudioUrl) {
            URL.revokeObjectURL(activeTtsAudioUrl);
            activeTtsAudioUrl = null;
        }

        if (activeTtsBotElement) {
            setSpeakerButtonState(activeTtsBotElement, "idle");
        }

        activeTtsBotElement = null;
        window.PlantCareTtsAudio = null;

        if (updateStatus) {
            setStatus("Voice playback stopped.");
        }
    }

    // Make the same stop function available to voice.js.
    window.PlantCareStopTTS = stopActiveTts;

    async function speakWithEdgeTTS(message, language, botElement) {
        if (!message || !message.trim()) return;

        // Clicking the active message's speaker a second time stops it.
        if (
            activeTtsBotElement === botElement &&
            (activeTtsAudio || activeTtsBotElement)
        ) {
            stopActiveTts(true);
            return;
        }

        // Only one chatbot response can play at a time.
        stopActiveTts(false);

        const requestId = ++ttsRequestId;
        activeTtsBotElement = botElement || null;
        setSpeakerButtonState(activeTtsBotElement, "speaking");
        setStatus("Generating natural voice response...");

        try {
            const response = await fetch("/api/tts", {
                method: "POST",
                headers: {
                    "Content-Type": "application/json"
                },
                body: JSON.stringify({
                    text: message,
                    language: language
                })
            });

            if (requestId !== ttsRequestId) return;

            if (!response.ok) {
                let errorMessage = "Unable to generate voice.";
                try {
                    const errorData = await response.json();
                    errorMessage = errorData.error || errorMessage;
                } catch (_) {}
                throw new Error(errorMessage);
            }

            const audioBlob = await response.blob();
            if (requestId !== ttsRequestId) return;

            if (!audioBlob.size) {
                throw new Error("The audio response is empty.");
            }

            activeTtsAudioUrl = URL.createObjectURL(audioBlob);
            const audio = new Audio(activeTtsAudioUrl);

            activeTtsAudio = audio;
            window.PlantCareTtsAudio = audio;

            audio.onended = () => {
                if (activeTtsAudio !== audio) return;

                if (activeTtsAudioUrl) {
                    URL.revokeObjectURL(activeTtsAudioUrl);
                    activeTtsAudioUrl = null;
                }

                activeTtsAudio = null;
                window.PlantCareTtsAudio = null;
                setSpeakerButtonState(activeTtsBotElement, "idle");
                activeTtsBotElement = null;
                setStatus("Voice response completed.");
            };

            audio.onerror = () => {
                if (activeTtsAudio !== audio) return;

                if (activeTtsAudioUrl) {
                    URL.revokeObjectURL(activeTtsAudioUrl);
                    activeTtsAudioUrl = null;
                }

                activeTtsAudio = null;
                window.PlantCareTtsAudio = null;
                setSpeakerButtonState(activeTtsBotElement, "idle");
                activeTtsBotElement = null;
                setStatus("Unable to play the generated audio.");
            };

            try {
                await audio.play();
                if (requestId === ttsRequestId) {
                    setStatus("🔊 Speaking in the selected language...");
                }
            } catch (playError) {
                console.warn("Audio playback was blocked:", playError);
                audio.controls = true;
                audio.style.display = "block";
                audio.style.width = "100%";
                audio.style.marginTop = "10px";

                const content = botElement?.querySelector(".chat-message-content");
                if (content) content.appendChild(audio);

                setSpeakerButtonState(botElement, "idle");
                setStatus("Audio ready. Press Play to hear the answer.");
            }
        } catch (error) {
            if (requestId !== ttsRequestId) return;

            console.warn("Edge TTS unavailable; trying browser speech synthesis:", error);

            // Fallback: read the answer using the browser's built-in voice.
            // This allows Listen to work even if the Flask /api/tts route is
            // missing, unavailable, or temporarily unable to generate audio.
            if ("speechSynthesis" in window && typeof SpeechSynthesisUtterance !== "undefined") {
                try {
                    const languageCodes = {
                        english: "en-IN",
                        kannada: "kn-IN",
                        telugu: "te-IN",
                        hindi: "hi-IN",
                        tamil: "ta-IN"
                    };

                    const languageCode =
                        window.PlantCareVoice?.getLanguageCode?.() ||
                        languageCodes[language] || "en-IN";

                    const utterance = new SpeechSynthesisUtterance(message);
                    utterance.lang = languageCode;
                    utterance.rate = 0.92;
                    utterance.pitch = 1;
                    utterance.volume = 1;

                    const availableVoices = window.speechSynthesis.getVoices();
                    const languagePrefix = languageCode.split("-")[0].toLowerCase();
                    const selectedVoice =
                        availableVoices.find(v => v.lang.toLowerCase() === languageCode.toLowerCase()) ||
                        availableVoices.find(v => v.lang.toLowerCase().startsWith(languagePrefix + "-"));

                    if (selectedVoice) utterance.voice = selectedVoice;

                    utterance.onstart = () => {
                        if (requestId === ttsRequestId) {
                            setSpeakerButtonState(botElement, "speaking");
                            setStatus("🔊 Reading with your browser's voice...");
                        }
                    };

                    utterance.onend = () => {
                        if (requestId === ttsRequestId) {
                            setSpeakerButtonState(botElement, "idle");
                            if (activeTtsBotElement === botElement) activeTtsBotElement = null;
                            setStatus("Voice response completed.");
                        }
                    };

                    utterance.onerror = (speechError) => {
                        if (requestId === ttsRequestId) {
                            setSpeakerButtonState(botElement, "idle");
                            if (activeTtsBotElement === botElement) activeTtsBotElement = null;
                            setStatus("Browser voice failed: " + (speechError.error || "speech unavailable"));
                        }
                    };

                    window.speechSynthesis.cancel();
                    window.speechSynthesis.resume();
                    window.speechSynthesis.speak(utterance);
                    return;
                } catch (fallbackError) {
                    console.error("Browser speech fallback failed:", fallbackError);
                }
            }

            setSpeakerButtonState(botElement, "idle");
            if (activeTtsBotElement === botElement) activeTtsBotElement = null;
            setStatus("Voice is unavailable. Check the /api/tts server route and browser speech support.");
        }
    }

    async function sendMessage(questionOverride = null) {

        if (isSending) return;

        const question = (
            questionOverride ?? chatInput.value
        ).trim();

        if (!question) {
            setStatus("Please enter a question first.");
            return;
        }

        const language =
            languageSelector?.value || "english";

        addMessage(question, "user");

        chatInput.value = "";

        isSending = true;
        sendButton.disabled = true;

        showTyping();

        setStatus("PlantCare AI is preparing your answer...");

        try {

            const response = await fetch("/api/chat", {
                method: "POST",
                headers: {
                    "Content-Type": "application/json"
                },
                body: JSON.stringify({
                    message: question,
                    language: language
                })
            });

            const data = await response.json();

            if (!response.ok) {
                throw new Error(
                    data.error || "Unable to get an answer."
                );
            }

            if (
                !data.answer ||
                typeof data.answer !== "string"
            ) {
                throw new Error(
                    "The chatbot returned an invalid response."
                );
            }

            removeTyping();

            const botElement = addMessage(data.answer, "bot");

            setStatus("Answer received.");

            // Automatically read new AI answers when Voice replies is enabled.
            if (voiceOutput?.checked) {
                const spokenText = markdownToPlainText(data.answer);
                speakWithEdgeTTS(spokenText, language, botElement);
            }

        } catch (error) {

            console.error("Chatbot error:", error);

            removeTyping();

            addMessage(
                error.message ||
                "Sorry, something went wrong. Please try again.",
                "bot"
            );

            setStatus("Unable to connect. Please try again.");

        } finally {

            isSending = false;
            sendButton.disabled = false;
            chatInput.focus();
        }
    }
    // Speaker controls are delegated so restored and newly added answers work.
    chatMessages.addEventListener("click", event => {
        const button = event.target.closest("[data-chat-speak]");
        if (!button) return;

        const botElement = button.closest(".bot-message");
        if (!botElement) return;

        const rawMessage = botElement.dataset.rawMessage || "";
        const spokenText = markdownToPlainText(rawMessage);
        const language = languageSelector?.value || "english";

        speakWithEdgeTTS(spokenText, language, botElement);
    });

    // Restore previous messages when the page loads.
    restoreConversation();

    // Add a speaker control to the static welcome message in chatbot_widget.html.
    const initialBotMessage = chatMessages.querySelector(".bot-message:not([data-raw-message])");
    if (initialBotMessage && !initialBotMessage.querySelector("[data-chat-speak]")) {
        const speakerButton = document.createElement("button");
        speakerButton.type = "button";
        speakerButton.className = "pc-message-speaker";
        speakerButton.dataset.chatSpeak = "true";
        speakerButton.setAttribute("aria-label", "Read this answer aloud");
        speakerButton.title = "Read this answer aloud";
        speakerButton.innerHTML = '<span aria-hidden="true">🔊</span><span class="pc-speaker-label">Listen</span>';
        initialBotMessage.appendChild(speakerButton);
        initialBotMessage.dataset.rawMessage =
            Array.from(initialBotMessage.querySelectorAll(".chat-message-content p"))
                .map(p => p.textContent.trim()).join("\\n\\n");
        initialBotMessage.dataset.sender = "bot";
    }

    // Send button.
    sendButton.addEventListener("click", () => {
        sendMessage();
    });

    // Enter sends; Shift + Enter creates a new line.
    chatInput.addEventListener("keydown", (event) => {

        if (
            event.key === "Enter" &&
            !event.shiftKey
        ) {
            event.preventDefault();
            sendMessage();
        }
    });

    // Suggested questions.
    document.querySelectorAll("[data-suggestion]").forEach(button => {

        button.addEventListener("click", () => {
            sendMessage(button.dataset.suggestion);
        });

    });

    // Expose the sending function for voice.js integration.
    window.PlantCareChatbot = {
        sendMessage
    };

    console.log("PlantCare AI Chatbot loaded successfully.");
});