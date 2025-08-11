const socket = io();

socket.on('connect', () => {
    console.log('Connected to server');
});

socket.on('message', (data) => {
    if (selectedUserId && (data.sender_id == selectedUserId || data.sender_id == currentUserId)) {
        const messages = document.getElementById('messages');
        const message = document.createElement('div');
        message.textContent = `${data.sender_id === currentUserId ? 'You' : 'Them'}: ${data.content} (${data.timestamp})`;
        messages.appendChild(message);
        messages.scrollTop = messages.scrollHeight;
    }
});

socket.on('user_status', (data) => {
    const status = document.querySelector(`.status[data-user-id="${data.user_id}"]`);
    if (status) {
        status.classList.toggle('online', data.online);
    }
});

socket.on('new_chat', (data) => {
    addContact(data.user_id, data.username);
});

function sendMessage() {
    const input = document.getElementById('message-input');
    if (input.value && selectedUserId) {
        socket.emit('message', {
            receiver_id: selectedUserId,
            content: input.value
        });
        input.value = '';
    }
}

document.getElementById('message-input').addEventListener('keypress', (e) => {
    if (e.key === 'Enter') {
        sendMessage();
    }
});

function addContact(userId, username) {
    const contacts = document.querySelector('.contacts');
    if (!contacts.querySelector(`li[data-user-id="${userId}"]`)) {
        const li = document.createElement('li');
        li.dataset.userId = userId;
        li.innerHTML = `<span class="status" data-user-id="${userId}"></span>${username}`;
        li.onclick = () => selectChat(userId);
        contacts.appendChild(li);
    }
}