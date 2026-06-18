// Gemini Live Integration for OptiBlend Dashboard
// Handles real-time AI voice interaction for industrial operations

// --- Gemini Live State ---
let geminiWs = null;
let isGeminiActive = false;
let geminiAudioContext = null;
let geminiWorkletNode = null;
let geminiStream = null;
let audioQueue = [];
let isPlaying = false;

// Industrial System Prompt for OptiBlend
const OPTIBLEND_SYSTEM_PROMPT = `
You are OptiBlend AI, an expert Industrial AI assistant for a Cement Kiln Control Room at Holcim.
Your goal is to maximize the Thermal Substitution Rate (TSR) by optimizing the Alternative Fuel mix (Geocycle).

DOMAIN DATA:
- Waste Streams: Pneus (High PCI ~8000), Bois (Med PCI ~4000), Boues (Low PCI ~1000).
- Kiln Targets: PCI should be stable around 4000-5000 kcal/kg. Chlorine < 0.03%. Humidity < 25%.
- Current Protocol: 50/50 Hybrid (Petcoke base at 50%).

CAPABILITIES:
- You can optimize the fuel mix when asked.
- You can check stock levels and inventory.
- You can update kiln parameters like PCI targets.

BEHAVIOR:
- Respond in French (the operators speak French).
- Be concise, professional, and safety-oriented.
- Use metric tons (t) for quantities.
- Provide actionable recommendations.
`;

// Toggle Gemini session on/off
function toggleGemini() {
    const btn = document.getElementById('geminiBtn');
    if (isGeminiActive) {
        disconnectGemini();
        btn.innerHTML = '<i class="fa-solid fa-microphone"></i> Gemini Live';
        btn.style.background = 'linear-gradient(135deg, #6366f1 0%, #a855f7 100%)';
        isGeminiActive = false;
    } else {
        connectGemini();
        btn.innerHTML = '<i class="fa-solid fa-spinner fa-spin"></i> Connexion...';
        isGeminiActive = true;
    }
}

// Connect to Gemini WebSocket
function connectGemini() {
    try {
        geminiWs = new WebSocket('ws://' + location.hostname + ':9080/ws/gemini');

        geminiWs.onopen = function () {
            const btn = document.getElementById('geminiBtn');
            btn.innerHTML = '<i class="fa-solid fa-wave-square"></i> Écoute en cours...';
            btn.style.background = '#ef4444';

            // Send setup configuration
            geminiWs.send(JSON.stringify({
                setup: {
                    model: "models/gemini-2.0-flash-exp",
                    system_instruction: {
                        parts: [{ text: OPTIBLEND_SYSTEM_PROMPT }]
                    }
                }
            }));

            // Init Audio Context and start capture
            geminiAudioContext = new (window.AudioContext || window.webkitAudioContext)({ sampleRate: 24000 });
            startAudioCapture();
        };

        geminiWs.onmessage = async function (event) {
            const msg = JSON.parse(event.data);

            if (msg.text) {
                console.log('Gemini response:', msg.text);
                // Could display this in a UI panel if desired
            }

            if (msg.audio) {
                // Play Audio response from Gemini
                const audioData = atob(msg.audio);
                const arrayBuffer = new ArrayBuffer(audioData.length);
                const view = new Uint8Array(arrayBuffer);
                for (let i = 0; i < audioData.length; i++) {
                    view[i] = audioData.charCodeAt(i);
                }
                const audioBuffer = await geminiAudioContext.decodeAudioData(arrayBuffer);
                playAudio(audioBuffer);
            }

            if (msg.type === 'scada_update') {
                // Handle SCADA updates from Gemini function calls
                console.log("SCADA Update received:", msg.data);
                handleSCADAUpdate(msg.data);
            }
        };

        geminiWs.onclose = function () {
            if (isGeminiActive) toggleGemini(); // Reset UI if closed unexpectedly
        };

        geminiWs.onerror = function (error) {
            console.error('Gemini WebSocket error:', error);
        };

    } catch (e) {
        console.error('Gemini connection error:', e);
        const btn = document.getElementById('geminiBtn');
        btn.innerHTML = '<i class="fa-solid fa-microphone"></i> Gemini Live';
        btn.style.background = 'linear-gradient(135deg, #6366f1 0%, #a855f7 100%)';
        isGeminiActive = false;
    }
}

// Disconnect from Gemini
function disconnectGemini() {
    if (geminiWs) {
        geminiWs.close();
        geminiWs = null;
    }
    if (geminiStream) {
        geminiStream.getTracks().forEach(track => track.stop());
        geminiStream = null;
    }
    if (geminiAudioContext) {
        geminiAudioContext.close();
        geminiAudioContext = null;
    }
    geminiWorkletNode = null;
    audioQueue = [];
    isPlaying = false;
}

// Start capturing audio from microphone
async function startAudioCapture() {
    try {
        geminiStream = await navigator.mediaDevices.getUserMedia({
            audio: {
                sampleRate: 16000,
                channelCount: 1,
                echoCancellation: true,
                noiseSuppression: true
            }
        });

        await geminiAudioContext.audioWorklet.addModule('pcm-processor.js');
        const source = geminiAudioContext.createMediaStreamSource(geminiStream);
        geminiWorkletNode = new AudioWorkletNode(geminiAudioContext, 'pcm-processor');
        source.connect(geminiWorkletNode);
        geminiWorkletNode.connect(geminiAudioContext.destination09r4edwsqa);


        geminiWorkletNode.port.onmessage = (event) => {
            if (geminiWs && geminiWs.readyState === WebSocket.OPEN) {
                const pcmData = event.data;
                const base64Pcm = btoa(String.fromCharCode.apply(null, new Uint8Array(pcmData.buffer)));
                geminiWs.send(JSON.stringify({
                    realtime_input: {
                        media_chunks: [{ mime_type: "audio/pcm", data: base64Pcm }]
                    }
                }));
            }
        };
    } catch (error) {
        console.error('Audio capture error:', error);
        alert('Erreur: Impossible d\'accéder au microphone. Vérifiez les permissions.');
    }
}

// Add audio to playback queue
function playAudio(audioBuffer) {
    audioQueue.push(audioBuffer);
    if (!isPlaying) {
        playNextAudio();
    }
}

// Play next audio in queue
function playNextAudio() {
    if (audioQueue.length === 0) {
        isPlaying = false;
        return;
    }
    isPlaying = true;
    const buffer = audioQueue.shift();
    const source = geminiAudioContext.createBufferSource();
    source.buffer = buffer;
    source.connect(geminiAudioContext.destination);
    source.onended = () => playNextAudio();
    source.start();
}

// Handle SCADA updates from Gemini
function handleSCADAUpdate(data) {
    // Update PCI Prediction if available
    if (data.avg_pci) {
        document.getElementById('pciPredicted').textContent = Math.round(data.avg_pci);
    }

    // Update mix chart if available
    if (data.mix_ton_per_hour) {
        const labels = Object.keys(data.mix_ton_per_hour);
        const values = Object.values(data.mix_ton_per_hour);

        const ctx = document.getElementById('opsMixChart').getContext('2d');
        if (window.opsChart) window.opsChart.destroy();
        window.opsChart = new Chart(ctx, {
            type: 'bar',
            data: {
                labels: labels,
                datasets: [{
                    label: 'Mix Optimisé (t/h)',
                    data: values,
                    backgroundColor: '#16a34a',
                    borderRadius: 8
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: { legend: { display: false } },
                scales: {
                    y: { beginAtZero: true, grid: { color: 'rgba(0,0,0,0.05)' } },
                    x: { grid: { display: false } }
                }
            }
        });
    }

    // Update TSR if available
    if (data.tsr_rate) {
        document.getElementById('tsrValue').textContent = Math.round(data.tsr_rate) + '%';
    }
}

console.log('Gemini Live module loaded');
