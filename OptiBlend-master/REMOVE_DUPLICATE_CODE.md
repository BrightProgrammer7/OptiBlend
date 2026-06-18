# Final Fix Required - Remove Duplicate Gemini Code

## Problem
`dash.html` has duplicate Gemini Live code causing the error:
```
Uncaught SyntaxError: Identifier 'geminiWs' has already been declared
```

## Solution

You need to **manually delete lines 676-744** in `dash.html`.

### Find and Delete These Lines:

Starting at line 676, find this block:
```javascript
        // --- Gemini Live State ---
        let geminiWs = null;
        let isGeminiActive = false;
        let audioContext = null;
        let audioQueue = [];
        let isPlaying = false;

        function toggleGemini() {
            // ... entire function ...
        }

        function connectGemini() {
            // ... entire function ...
        }
```

**Delete everything from line 676 down to (and including) line 744** which ends with:
```javascript
            }
        }
```

### Keep These Lines:

Make sure you **KEEP** the wasteStreams initialization (around line 746):
```javascript
        // Initial Waste Data
        let wasteStreams = [
            { name: "Pneus", pci: 8000, chlorine: 0.01, sulfur: 1.5, humidity: 0.02, stock: 100 },
            { name: "Bois", pci: 4000, chlorine: 0.02, sulfur: 0.1, humidity: 0.20, stock: 50 },
            { name: "Boues", pci: 1000, chlorine: 0.05, sulfur: 0.2, humidity: 0.60, stock: 200 }
        ];
```

## Why This is Needed

- `gemini-live.js` already has all the Gemini functions
- The old code in `dash.html` conflicts with the new module
- Once removed, only `gemini-live.js` will handle Gemini functionality

## After Deleting

Refresh the page and you should see:
- ✅ "Gemini Live module loaded" (no errors)
- ✅ Button works (though WebSocket will fail until backend is implemented)
- ✅ No duplicate variable errors
