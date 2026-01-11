const readline = require('readline');
const path = require('path');
const fs = require('fs');
const { createCanvas, registerFont } = require('canvas');

const FONT_MAP = {
    "mono": "/home/ubuntu/tfwang/code/docvis/zytao/text2diagram_dev/resources/fonts/IBMPlexMono-Medium.ttf",
    "sans": "/home/ubuntu/tfwang/code/docvis/zytao/text2diagram_dev/resources/fonts/IBMPlexSans-Medium.ttf",
    "serif": "/home/ubuntu/tfwang/code/docvis/zytao/text2diagram_dev/resources/fonts/IBMPlexSerif-Medium.ttf",
    "draw": "/home/ubuntu/tfwang/code/docvis/zytao/text2diagram_dev/resources/fonts/Shantell_Sans-Informal_Regular.ttf"
};

console.error(`[Node] Service starting...`);
Object.entries(FONT_MAP).forEach(([alias, filePath]) => {
    if (fs.existsSync(filePath)) {
        registerFont(filePath, { family: alias });
        console.error(`[Node] Font registered: ${alias}`);
    } else {
        console.error(`[Node] ⚠️ Font file missing: ${filePath}`);
    }
});

const canvas = createCanvas(100, 100);
const ctx = canvas.getContext('2d');

const rl = readline.createInterface({
    input: process.stdin,
    output: process.stdout,
    terminal: false
});


rl.on('line', (line) => {

    if (!line.trim()) return;

    try {
        const task = JSON.parse(line);

        if (task.command === 'exit') {
            console.error('[Node] Shutting down.');
            process.exit(0);
        }

        if (!task.id || !task.text || !task.fontSize) {
            throw new Error('Missing required fields (id, text, fontSize)');
        }

        const fontFamily = (task.font && FONT_MAP[task.font]) ? task.font : 'sans-serif';
        
        ctx.font = `${task.fontSize}px "${fontFamily}"`;

        const width = ctx.measureText(task.text).width;

        const response = {
            id: task.id,
            width: width,
            status: 'ok'
        };
        console.log(JSON.stringify(response));

    } catch (error) {
        const errorResponse = {
            id: null,
            status: 'error',
            message: error.message,
            input: line
        };
        console.log(JSON.stringify(errorResponse));
    }
});

rl.on('close', () => {
    process.exit(0);
});