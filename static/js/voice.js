/* =========================================
   PlantCare AI - Complete Voice Assistant
   Speech Recognition + Text-to-Speech
========================================= */

(function () {
    "use strict";

    // Browser speech recognition support
    const SpeechRecognition =
        window.SpeechRecognition ||
        window.webkitSpeechRecognition;

    // Supported application languages
    const languages = {
        english: "en-IN",
        kannada: "kn-IN",
        telugu: "te-IN",
        hindi: "hi-IN",
        tamil: "ta-IN"
    };

    let recognition = null;
    let isListening = false;

    const voice = {

        supported: !!SpeechRecognition,

        // Get selected application language
        getLanguage() {
            const selector = document.querySelector(
                "[data-voice-language]"
            );

            return selector?.value || "english";
        },

        // Get browser language code
        getLanguageCode() {
            return languages[this.getLanguage()] || "en-IN";
        },

        // Update voice status message
        setStatus(message) {
            const status = document.querySelector(
                "[data-voice-status]"
            );

            if (status) {
                status.textContent = message;
            }
        },

        // Enable and disable microphone buttons
        updateButtons(listening) {
            const startButton = document.querySelector(
                "[data-voice-start]"
            );

            const stopButton = document.querySelector(
                "[data-voice-stop]"
            );

            if (startButton) {
                startButton.disabled = listening;
            }

            if (stopButton) {
                stopButton.disabled = !listening;
            }
        },

        // Start microphone input
        start() {

            if (!SpeechRecognition) {
                this.setStatus(
                    "Speech recognition is not supported in this browser. Try Chrome or Edge."
                );
                return;
            }

            if (isListening) return;

            const input = document.querySelector(
                "[data-chat-input]"
            );

            if (!input) {
                console.error("PlantCare chat input not found.");
                return;
            }

            // Stop any previous recognition instance
            if (recognition) {
                try {
                    recognition.abort();
                } catch (error) {
                    console.warn(error);
                }
            }

            recognition = new SpeechRecognition();

            recognition.lang = this.getLanguageCode();
            recognition.continuous = false;
            recognition.interimResults = false;
            recognition.maxAlternatives = 1;

            recognition.onstart = () => {
                isListening = true;

                this.setStatus(
                    "🎤 Listening... Speak now."
                );

                this.updateButtons(true);
            };

            recognition.onresult = (event) => {

                const transcript =
                    event.results[0][0].transcript;

                input.value = transcript;

                input.dispatchEvent(
                    new Event("input", {
                        bubbles: true
                    })
                );

                this.setStatus(
                    "Voice captured. Press Send to submit."
                );
            };

            recognition.onerror = (event) => {

                console.error(
                    "Speech recognition error:",
                    event.error
                );

                const messages = {
                    "not-allowed":
                        "Microphone permission was denied. Allow microphone access in your browser.",

                    "service-not-allowed":
                        "Your browser does not allow speech recognition.",

                    "no-speech":
                        "No speech detected. Please try again.",

                    "network":
                        "Network error during speech recognition.",

                    "audio-capture":
                        "No microphone was detected."
                };

                this.setStatus(
                    messages[event.error] ||
                    "Microphone recognition failed. Please try again."
                );
            };

            recognition.onend = () => {
                isListening = false;
                this.updateButtons(false);
            };

            try {
                recognition.start();
            } catch (error) {
                console.error(
                    "Unable to start microphone:",
                    error
                );

                this.setStatus(
                    "Unable to start the microphone. Please try again."
                );

                isListening = false;
                this.updateButtons(false);
            }
        },

        // Stop microphone input
        stop() {

            if (recognition && isListening) {
                recognition.stop();
            }
        },

        // Speak chatbot answer
        speak(message) {

            if (!("speechSynthesis" in window)) {
                this.setStatus(
                    "Voice output is not supported in this browser."
                );
                return;
            }

            if (!message || !message.trim()) {
                return;
            }

            const synth = window.speechSynthesis;
            const languageCode = this.getLanguageCode();

            // Stop previous speech
            synth.cancel();

            const utterance =
                new SpeechSynthesisUtterance(message);

            utterance.lang = languageCode;
            utterance.rate = 0.92;
            utterance.pitch = 1;
            utterance.volume = 1;

            let speechStarted = false;
            let fallbackTimer = null;

            // Select a suitable installed voice
            const startSpeaking = () => {

                if (speechStarted) return;

                speechStarted = true;

                if (fallbackTimer) {
                    clearTimeout(fallbackTimer);
                }

                synth.removeEventListener(
                    "voiceschanged",
                    startSpeaking
                );

                const availableVoices = synth.getVoices();

                const exactVoice = availableVoices.find(
                    item =>
                        item.lang.toLowerCase() ===
                        languageCode.toLowerCase()
                );

                const languagePrefix =
                    languageCode.split("-")[0].toLowerCase();

                const regionalVoice = availableVoices.find(
                    item =>
                        item.lang.toLowerCase().startsWith(
                            languagePrefix + "-"
                        )
                );

                const selectedVoice =
                    exactVoice || regionalVoice;

                if (selectedVoice) {
                    utterance.voice = selectedVoice;

                    console.log(
                        "PlantCare selected voice:",
                        selectedVoice.name,
                        selectedVoice.lang
                    );
                } else {
                    console.warn(
                        "No matching voice found for",
                        languageCode,
                        "- using browser default voice."
                    );
                }

                utterance.onstart = () => {
                    this.setStatus("🔊 Speaking...");
                };

                utterance.onend = () => {
                    this.setStatus(
                        "Voice response completed."
                    );
                };

                utterance.onerror = (event) => {
                    console.error(
                        "Speech output error:",
                        event.error
                    );

                    this.setStatus(
                        "Voice playback failed. Check your browser's speech voices."
                    );
                };

                synth.resume();
                synth.speak(utterance);
            };

            this.setStatus(
                "Preparing voice response..."
            );

            // Some browsers load voices asynchronously
            const availableVoices = synth.getVoices();

            if (availableVoices.length > 0) {

                startSpeaking();

            } else {

                synth.addEventListener(
                    "voiceschanged",
                    startSpeaking
                );

                // Fallback if voiceschanged does not fire
                fallbackTimer = setTimeout(
                    startSpeaking,
                    1200
                );
            }
        },

        // Stop chatbot voice output
        stopSpeaking() {

            // Stop the chatbot's Edge TTS player and reset its message speaker button.
            if (typeof window.PlantCareStopTTS === "function") {
                window.PlantCareStopTTS(false);
            } else if (window.PlantCareTtsAudio) {
                window.PlantCareTtsAudio.pause();
                window.PlantCareTtsAudio.currentTime = 0;
                window.PlantCareTtsAudio = null;
            }

            // Also stop any browser-based speech synthesis.
            if ("speechSynthesis" in window) {
                window.speechSynthesis.cancel();
            }

            this.setStatus("Voice playback stopped.");
        },
    };

    // Make voice functions available to chatbot.js
    window.PlantCareVoice = voice;

    // Connect microphone and stop-speaking buttons
    document.addEventListener("click", (event) => {

        const target = event.target;

        if (!(target instanceof Element)) return;

        if (target.closest("[data-voice-start]")) {
            voice.start();
        }

        if (target.closest("[data-voice-stop]")) {
            voice.stop();
        }

        if (target.closest("[data-voice-stop-speaking]")) {
            voice.stopSpeaking();
        }
    });

    // Update language and stop current voice activity
    document.addEventListener("change", (event) => {

        if (
            event.target.matches &&
            event.target.matches("[data-voice-language]")
        ) {
            voice.stop();
            voice.stopSpeaking();

            voice.setStatus(
                "Language changed. Ready."
            );
        }
    });

    console.log(
        "PlantCare AI Voice Assistant loaded successfully."
    );

})();