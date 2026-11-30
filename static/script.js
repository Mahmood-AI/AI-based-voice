const chatBox = document.getElementById("chatBox");
const messageInput = document.getElementById("messageInput");
const sendBtn = document.getElementById("sendBtn");
const recordBtn = document.getElementById("recordBtn");
const voiceSelect = document.getElementById("voiceSelect");
const statusText = document.getElementById("statusText");
const audioPlayer = document.getElementById("audioPlayer");
const newChatBtn = document.getElementById("newChatBtn");

let mediaRecorder = null;
let audioChunks = [];
let isRecording = false;

function addMessage(text, sender = "assistant") {
    const div = document.createElement("div");
    div.className = `msg ${sender}`;
    div.textContent = text;
    chatBox.appendChild(div);
    chatBox.scrollTop = chatBox.scrollHeight;
}

function setStatus(text) {
    statusText.textContent = text;
}

function playBase64Audio(base64Data) {
    if (!base64Data) return;
    const audioSrc = `data:audio/mp3;base64,${base64Data}`;
    audioPlayer.src = audioSrc;
    audioPlayer.play().catch((err) => {
        console.warn("Autoplay prevented by browser:", err);
    });
}

async function sendMessageToBackend(userMessage) {
    const trimmed = userMessage.trim();
    if (!trimmed) return;

    addMessage(trimmed, "user");
    messageInput.value = "";
    setStatus("Thinking with Gemini...");
    sendBtn.disabled = true;

    try {
        const response = await fetch("/process-message", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
                userMessage: trimmed,
                voice: voiceSelect.value,
            }),
        });

        const data = await response.json();
        const replyText = data.openaiResponseText || "No response received.";
        addMessage(replyText, "assistant");

        if (data.openaiResponseSpeech) {
            playBase64Audio(data.openaiResponseSpeech);
        }
        setStatus("Response ready.");
    } catch (error) {
        console.error("Error sending message:", error);
        addMessage("Error communicating with server.", "system");
        setStatus("Error occurred.");
    } finally {
        sendBtn.disabled = false;
    }
}

async function sendAudioToSpeechToText(audioBlob) {
    setStatus("Transcribing speech...");
    try {
        const arrayBuffer = await audioBlob.arrayBuffer();
        const response = await fetch("/speech-to-text", {
            method: "POST",
            headers: { "Content-Type": "application/octet-stream" },
            body: arrayBuffer,
        });

        const data = await response.json();
        const transcribedText = (data.text || "").trim();

        if (!transcribedText) {
            setStatus("No speech detected.");
            return;
        }

        await sendMessageToBackend(transcribedText);
    } catch (error) {
        console.error("Error in STT request:", error);
        setStatus("Failed to transcribe audio.");
    }
}

async function toggleRecording() {
    if (!isRecording) {
        try {
            const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
            mediaRecorder = new MediaRecorder(stream);
            audioChunks = [];

            mediaRecorder.ondataavailable = (event) => {
                if (event.data.size > 0) {
                    audioChunks.push(event.data);
                }
            };

            mediaRecorder.onstop = async () => {
                stream.getTracks().forEach((track) => track.stop());
                const audioBlob = new Blob(audioChunks, { type: "audio/wav" });
                await sendAudioToSpeechToText(audioBlob);
            };

            mediaRecorder.start();
            isRecording = true;
            recordBtn.classList.add("recording");
            recordBtn.textContent = "⏹ Stop";
            setStatus("Recording... speak now.");
        } catch (err) {
            console.error("Microphone permission error:", err);
            setStatus("Microphone access denied or unavailable.");
        }
    } else {
        mediaRecorder.stop();
        isRecording = false;
        recordBtn.classList.remove("recording");
        recordBtn.textContent = "🎙️ Record";
    }
}

sendBtn.addEventListener("click", () => {
    sendMessageToBackend(messageInput.value);
});

messageInput.addEventListener("keydown", (event) => {
    if (event.key === "Enter") {
        sendMessageToBackend(messageInput.value);
    }
});

recordBtn.addEventListener("click", toggleRecording);