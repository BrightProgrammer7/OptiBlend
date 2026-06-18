# Quick Fix for dash.html

The file has syntax errors from previous edits. Here's what you need to do:

## Problem
Lines 740-743 in `dash.html` contain malformed JavaScript that's causing the syntax error.

## Solution

**Find these lines (around line 740-743):**
```javascript
            } catch (e) {
                { name: "Bois", pci: 4000, chlorine: 0.02, sulfur: 0.1, humidity: 0.20, stock: 50 },
                { name: "Boues", pci: 1000, chlorine: 0.05, sulfur: 0.2, humidity: 0.60, stock: 200 }
        ];
```

**Replace with:**
```javascript
            } catch (e) {
                console.error('Gemini connection error:', e);
            }
        }

        // Initial Waste Data
        let wasteStreams = [
            { name: "Pneus", pci: 8000, chlorine: 0.01, sulfur: 1.5, humidity: 0.02, stock: 100 },
            { name: "Bois", pci: 4000, chlorine: 0.02, sulfur: 0.1, humidity: 0.20, stock: 50 },
            { name: "Boues", pci: 1000, chlorine: 0.05, sulfur: 0.2, humidity: 0.60, stock: 200 }
        ];
```

## Then Add Script Tag

In the `<head>` section, after line 15 (the jspdf script), add:
```html
<script src="gemini-live.js"></script>
```

That's it! These two manual edits will fix everything.
