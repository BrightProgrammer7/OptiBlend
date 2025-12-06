# Gemini Live Verification Plan

## Objective
Verify the full integration of Gemini Live into the `unified_server.py` and `dash.html`, ensuring real-time communication, audio playback, and SCADA control.

## Steps

1.  **Verify Server Status**
    *   [x] Ensure `unified_server.py` is running on port 9080.
    *   [x] Verify `dash.html` is served correctly.

2.  **Browser Verification**
    *   [ ] Open `http://localhost:9080/dash.html` in the browser.
    *   [ ] Check browser console for any JavaScript errors.
    *   [ ] Verify WebSocket connection to `/ws` (Telemetry) is established.

3.  **Gemini Connection Test**
    *   [ ] Click "Gemini Live" button.
    *   [ ] Verify button state changes to "Arrêter Gemini".
    *   [ ] Verify "Connecté" status indicator appears.
    *   [ ] Check console for "Audio received" or "Gemini Text" logs.

4.  **Audio Playback Implementation**
    *   [ ] Implement `playAudio(base64Audio)` function in `dash.html`.
    *   [ ] Decode base64 audio and play using Web Audio API.
    *   [ ] Verify audio can be heard when Gemini speaks.

5.  **SCADA Integration**
    *   [ ] Verify `scada_update` messages are received.
    *   [ ] Ensure `wasteStreams` or `opsChart` are updated dynamically based on Gemini's actions.

6.  **Cleanup**
    *   [ ] Remove `main.py` once verification is complete.
