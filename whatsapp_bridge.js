const { Client, LocalAuth } = require('whatsapp-web.js');
const qrcode = require('qrcode-terminal');
const express = require('express');
const bodyParser = require('body-parser');

const app = express();
app.use(bodyParser.json());

// Initialize WhatsApp client
const client = new Client({
    authStrategy: new LocalAuth({
        dataPath: './whatsapp_session'
    }),
    puppeteer: {
        args: ['--no-sandbox', '--disable-setuid-sandbox']
    }
});

// QR code generation
client.on('qr', (qr) => {
    console.log('🔍 Scan this QR code with WhatsApp:');
    qrcode.generate(qr, { small: true });
});

// Client ready
client.on('ready', async () => {
    console.log('✅ WhatsApp client is ready!');
    
    // List all groups with their IDs
    console.log('\n📋 Your WhatsApp Groups:');
    console.log('========================');
    try {
        const chats = await client.getChats();
        chats.forEach(chat => {
            if (chat.isGroup && !chat.isChannel) {
                console.log(`📌 ${chat.name}`);
                console.log(`   ID: ${chat.id._serialized}`);
                console.log('');
            }
        });
        console.log('========================');
        console.log('Copy the ID of your target group and add to .env as WHATSAPP_GROUP_ID\n');
    } catch (err) {
        console.log('Could not fetch chats:', err.message);
    }
});

// Log incoming messages with chat ID (helpful for getting group IDs)
client.on('message', async (msg) => {
    try {
        const chat = await msg.getChat();
        console.log(`📩 Message from: ${chat.name || 'Unknown'}`);
        console.log(`   Chat ID: ${msg.from}`);
        console.log(`   Is Group: ${chat.isGroup}`);
        console.log(`   Message: ${msg.body ? msg.body.substring(0, 50) : ''}...`);
        console.log('---');
    } catch (error) {
        // Skip messages that can't be processed (channels, broadcasts, etc.)
        console.log(`⚠️ Could not process message from ${msg.from}: ${error.message}`);
    }
});

// Handle disconnection
client.on('disconnected', (reason) => {
    console.log('❌ WhatsApp disconnected:', reason);
});

// API endpoint to send messages
app.post('/send', async (req, res) => {
    try {
        const { chatId, message } = req.body;
        
        if (!chatId || !message) {
            return res.status(400).json({
                success: false,
                error: 'chatId and message are required'
            });
        }

        await client.sendMessage(chatId, message);
        
        res.json({
            success: true,
            message: 'Message sent successfully'
        });
    } catch (error) {
        console.error('Error sending message:', error);
        res.status(500).json({
            success: false,
            error: error.message
        });
    }
});

// Health check endpoint
app.get('/health', (req, res) => {
    res.json({
        status: 'running',
        ready: client.info ? true : false
    });
});

// Get chat list
app.get('/chats', async (req, res) => {
    try {
        const chats = await client.getChats();
        const chatList = chats.map(chat => ({
            id: chat.id._serialized,
            name: chat.name,
            isGroup: chat.isGroup
        }));
        
        res.json({
            success: true,
            chats: chatList
        });
    } catch (error) {
        res.status(500).json({
            success: false,
            error: error.message
        });
    }
});

// Start server
const PORT = 3000;
app.listen(PORT, () => {
    console.log(`🚀 WhatsApp bridge running on port ${PORT}`);
});

// Initialize WhatsApp client
client.initialize();