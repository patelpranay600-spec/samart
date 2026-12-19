(function () {
    // Prevent duplicate injection
    if (document.getElementById('prabandhan-ai-root')) return;

    const API_ENDPOINT = '/api/v1/prabandhan_ai/chat';
    let chatHistory = [];

    function getSession() {
        try {
            return JSON.parse(localStorage.getItem('samarth_session') || '{}');
        } catch {
            return {};
        }
    }

    // 1. Inject Styles (Matches Samarth OS Dark Theme)
    const style = document.createElement('style');
    style.textContent = `
        #prabandhan-ai-root {
            position: fixed;
            bottom: 24px;
            right: 24px;
            z-index: 9999;
            font-family: 'Outfit', system-ui, sans-serif;
        }
        .pai-fab {
            width: 58px;
            height: 58px;
            border-radius: 50%;
            border: 1px solid rgba(56, 189, 248, 0.4);
            background: linear-gradient(135deg, #38bdf8 0%, #0284c7 100%);
            color: #fff;
            font-size: 24px;
            cursor: pointer;
            box-shadow: 0 10px 25px rgba(56, 189, 248, 0.35);
            display: flex;
            align-items: center;
            justify-content: center;
            transition: transform 0.2s ease, box-shadow 0.2s ease;
        }
        .pai-fab:hover {
            transform: translateY(-2px) scale(1.04);
            box-shadow: 0 14px 30px rgba(56, 189, 248, 0.5);
        }
        .pai-window {
            position: absolute;
            bottom: 74px;
            right: 0;
            width: 370px;
            max-width: calc(100vw - 32px);
            height: 520px;
            max-height: calc(100vh - 120px);
            background: rgba(15, 23, 42, 0.94);
            backdrop-filter: blur(20px);
            -webkit-backdrop-filter: blur(20px);
            border: 1px solid rgba(255, 255, 255, 0.1);
            border-radius: 18px;
            box-shadow: 0 25px 50px -12px rgba(0, 0, 0, 0.7);
            display: none;
            flex-direction: column;
            overflow: hidden;
            color: #f8fafc;
        }
        .pai-window.open {
            display: flex;
        }
        .pai-header {
            padding: 14px 18px;
            background: rgba(19, 28, 47, 0.9);
            border-bottom: 1px solid rgba(255, 255, 255, 0.08);
            display: flex;
            align-items: center;
            justify-content: space-between;
        }
        .pai-title {
            font-weight: 600;
            font-size: 15px;
            display: flex;
            align-items: center;
            gap: 8px;
        }
        .pai-dot {
            width: 8px;
            height: 8px;
            border-radius: 50%;
            background: #10b981;
            box-shadow: 0 0 8px #10b981;
        }
        .pai-close {
            background: none;
            border: none;
            color: #94a3b8;
            font-size: 20px;
            cursor: pointer;
            line-height: 1;
        }
        .pai-close:hover { color: #fff; }
        .pai-messages {
            flex: 1;
            padding: 16px;
            overflow-y: auto;
            display: flex;
            flex-direction: column;
            gap: 12px;
        }
        .pai-msg {
            max-width: 85%;
            padding: 10px 14px;
            border-radius: 12px;
            font-size: 13.5px;
            line-height: 1.5;
            white-space: pre-wrap;
            word-wrap: break-word;
        }
        .pai-msg.user {
            align-self: flex-end;
            background: linear-gradient(135deg, #38bdf8 0%, #0284c7 100%);
            color: #fff;
            border-bottom-right-radius: 4px;
        }
        .pai-msg.bot {
            align-self: flex-start;
            background: rgba(30, 41, 59, 0.85);
            border: 1px solid rgba(255, 255, 255, 0.06);
            color: #e2e8f0;
            border-bottom-left-radius: 4px;
        }
        .pai-actions {
            display: flex;
            flex-wrap: wrap;
            gap: 6px;
            margin-top: 6px;
        }
        .pai-badge {
            font-size: 11px;
            padding: 3px 8px;
            border-radius: 999px;
            background: rgba(16, 185, 129, 0.14);
            border: 1px solid rgba(16, 185, 129, 0.3);
            color: #34d399;
            font-weight: 500;
        }
        .pai-input-bar {
            padding: 12px;
            border-top: 1px solid rgba(255, 255, 255, 0.08);
            display: flex;
            gap: 8px;
            background: rgba(11, 17, 32, 0.85);
        }
        .pai-input {
            flex: 1;
            background: rgba(30, 41, 59, 0.7);
            border: 1px solid rgba(255, 255, 255, 0.1);
            border-radius: 10px;
            padding: 10px 12px;
            color: #fff;
            font-size: 13.5px;
            outline: none;
        }
        .pai-input:focus {
            border-color: #38bdf8;
        }
        .pai-send {
            background: #38bdf8;
            color: #0b1120;
            border: none;
            border-radius: 10px;
            padding: 0 14px;
            font-weight: 600;
            font-size: 13.5px;
            cursor: pointer;
        }
        .pai-send:disabled {
            opacity: 0.5;
            cursor: not-allowed;
        }
    `;
    document.head.appendChild(style);

    // 2. Inject Widget DOM
    const root = document.createElement('div');
    root.id = 'prabandhan-ai-root';
    root.innerHTML = `
        <div class="pai-window" id="paiWindow">
            <div class="pai-header">
                <div class="pai-title">
                    <span class="pai-dot"></span>
                    Prabandhan AI Agent
                </div>
                <button class="pai-close" id="paiClose" aria-label="Close">&times;</button>
            </div>
            <div class="pai-messages" id="paiMessages"></div>
            <div class="pai-input-bar">
                <input type="text" class="pai-input" id="paiInput" placeholder="Ask or command Samarth OS..." />
                <button class="pai-send" id="paiSend">Send</button>
            </div>
        </div>
        <button class="pai-fab" id="paiFab" aria-label="Open Prabandhan AI">⚡</button>
    `;
    document.body.appendChild(root);

    const win = document.getElementById('paiWindow');
    const fab = document.getElementById('paiFab');
    const closeBtn = document.getElementById('paiClose');
    const messagesEl = document.getElementById('paiMessages');
    const inputEl = document.getElementById('paiInput');
    const sendBtn = document.getElementById('paiSend');

    // Welcome message
    const session = getSession();
    const greetingName = session.full_name ? ` ${session.full_name}` : '';
    appendMessage('bot', `Hi${greetingName}! I can check your attendance, track canteen orders, or file a grievance ticket. What do you need?`);

    // 3. Toggle Handlers
    fab.addEventListener('click', () => {
        win.classList.toggle('open');
        if (win.classList.contains('open')) inputEl.focus();
    });
    closeBtn.addEventListener('click', () => win.classList.remove('open'));

    function appendMessage(role, text, actions = []) {
        const bubble = document.createElement('div');
        bubble.className = `pai-msg ${role}`;
        bubble.textContent = text;

        if (actions && actions.length > 0) {
            const actionsWrap = document.createElement('div');
            actionsWrap.className = 'pai-actions';
            actions.forEach((act) => {
                const badge = document.createElement('span');
                badge.className = 'pai-badge';
                badge.textContent = `⚡ ${act.tool}`;
                actionsWrap.appendChild(badge);
            });
            bubble.appendChild(actionsWrap);
        }

        messagesEl.appendChild(bubble);
        messagesEl.scrollTop = messagesEl.scrollHeight;
        return bubble;
    }

    // 4. Send Message to Agentic Backend
    async function sendMessage() {
        const text = inputEl.value.trim();
        if (!text) return;

        const currentSession = getSession();
        const enrollmentNumber = currentSession.user_id || currentSession.enrollment_number || 'UNKNOWN';

        appendMessage('user', text);
        inputEl.value = '';
        inputEl.disabled = true;
        sendBtn.disabled = true;

        const thinkingBubble = appendMessage('bot', 'Thinking & executing tools...');

        try {
            const res = await fetch(API_ENDPOINT, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    ...(currentSession.token ? { 'Authorization': `Bearer ${currentSession.token}` } : {})
                },
                body: JSON.stringify({
                    message: text,
                    enrollment_number: String(enrollmentNumber),
                    history: chatHistory.slice(-10) // Keep last 10 turns for context
                })
            });

            const data = await res.json();
            if (!res.ok) throw new Error(data.detail || 'Agent request failed.');

            thinkingBubble.remove();
            appendMessage('bot', data.reply || 'Done.', data.actions_taken || []);

            // Update conversation memory
            chatHistory.push({ role: 'user', content: text });
            chatHistory.push({ role: 'assistant', content: data.reply || '' });
        } catch (err) {
            thinkingBubble.remove();
            appendMessage('bot', `Error: ${err.message}`);
        } finally {
            inputEl.disabled = false;
            sendBtn.disabled = false;
            inputEl.focus();
        }
    }

    sendBtn.addEventListener('click', sendMessage);
    inputEl.addEventListener('keydown', (e) => {
        if (e.key === 'Enter') sendMessage();
    });
})();