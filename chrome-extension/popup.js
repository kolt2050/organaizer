// ==================== Переключение вкладок ====================
document.querySelectorAll('.tab-btn').forEach(btn => {
    btn.addEventListener('click', () => {
        const tab = btn.dataset.tab;
        document.querySelectorAll('.tab-btn').forEach(b => b.classList.remove('active'));
        document.querySelectorAll('.tab-content').forEach(c => c.classList.remove('active'));
        btn.classList.add('active');
        document.getElementById('tab-' + tab).classList.add('active');
    });
});

// ==================== Открыть органайзер ====================
document.getElementById('openFullPage').addEventListener('click', () => {
    chrome.tabs.create({ url: 'fullpage.html' });
});

// ==================== Настройки Яндекс Диска ====================
const YANDEX_SETTINGS_KEY = 'yandexDiskSettings';

function loadYandexSettings() {
    chrome.storage.local.get([YANDEX_SETTINGS_KEY], (result) => {
        const settings = result[YANDEX_SETTINGS_KEY] || {};
        document.getElementById('yandexEnabled').checked = settings.enabled || false;
        document.getElementById('yandexToken').value = settings.token || '';
        document.getElementById('yandexPath').value = settings.path || '/DB/organaizer.json';
        document.getElementById('yandexInterval').value = settings.interval || 30;
        toggleYandexFields(settings.enabled);
    });
}

function toggleYandexFields(enabled) {
    const inputs = ['yandexToken', 'yandexPath', 'yandexInterval'];
    inputs.forEach(id => {
        document.getElementById(id).style.opacity = enabled ? '1' : '0.5';
        document.getElementById(id).disabled = !enabled;
    });
}

// Автосохранение при вводе текста в поля Яндекс Диска
['yandexToken', 'yandexPath', 'yandexInterval'].forEach(id => {
    document.getElementById(id).addEventListener('input', () => {
        const settings = {
            enabled: document.getElementById('yandexEnabled').checked,
            token: document.getElementById('yandexToken').value.trim(),
            path: document.getElementById('yandexPath').value.trim() || '/DB/organaizer.json',
            interval: parseInt(document.getElementById('yandexInterval').value) || 30
        };
        chrome.storage.local.set({ [YANDEX_SETTINGS_KEY]: settings });
    });
});

document.getElementById('yandexEnabled').addEventListener('change', (e) => {
    toggleYandexFields(e.target.checked);
});

document.getElementById('saveYandexSettings').addEventListener('click', () => {
    const settings = {
        enabled: document.getElementById('yandexEnabled').checked,
        token: document.getElementById('yandexToken').value.trim(),
        path: document.getElementById('yandexPath').value.trim() || '/DB/organaizer.json',
        interval: parseInt(document.getElementById('yandexInterval').value) || 30
    };

    if (settings.enabled && !settings.token) {
        showYandexStatus('Ошибка: укажите OAuth токен', 'error');
        return;
    }

    chrome.storage.local.set({ [YANDEX_SETTINGS_KEY]: settings }, () => {
        showYandexStatus('Настройки сохранены!', 'success');
        if (settings.enabled) {
            showYandexStatus('Проверка соединения...', 'info');
            testYandexConnection(settings);
        }
    });
});

function showYandexStatus(msg, type) {
    const el = document.getElementById('yandexStatus');
    el.textContent = msg;
    el.style.color = type === 'error' ? '#ff6b6b' : type === 'success' ? '#98fb98' : '#ffd700';
    setTimeout(() => { el.textContent = ''; }, 5000);
}

async function testYandexConnection(settings) {
    try {
        const resp = await fetch('https://cloud-api.yandex.net/v1/disk/resources/download?path=' + encodeURIComponent(settings.path), {
            headers: { 'Authorization': 'OAuth ' + settings.token }
        });

        if (resp.status === 200) {
            showYandexStatus('БД найдена, загрузка начнётся при открытии', 'success');
        } else if (resp.status === 404) {
            showYandexStatus('Файл не найден — будет создан при первом сохранении', 'info');
        } else {
            showYandexStatus('Ошибка: ' + resp.status, 'error');
        }
    } catch (e) {
        showYandexStatus('Ошибка сети: ' + e.message, 'error');
    }
}

loadYandexSettings();

// ==================== Настройки Google Drive ====================
const GOOGLE_DRIVE_SETTINGS_KEY = 'googleDriveSettings';

/**
 * Извлекает folderId из ссылки на папку Google Drive
 * Формат: https://drive.google.com/drive/folders/FOLDER_ID?...
 */
function extractGoogleDriveFolderId(link) {
    const match = link.match(/\/folders\/([a-zA-Z0-9_-]+)/);
    return match ? match[1] : null;
}

function loadGoogleDriveSettings() {
    chrome.storage.local.get([GOOGLE_DRIVE_SETTINGS_KEY], (result) => {
        const settings = result[GOOGLE_DRIVE_SETTINGS_KEY] || {};
        document.getElementById('googleDriveEnabled').checked = settings.enabled || false;
        document.getElementById('googleDriveApiKey').value = settings.apiKey || '';
        document.getElementById('googleDriveFolderLink').value = settings.folderLink || '';
        document.getElementById('googleDriveInterval').value = settings.interval || 30;
        toggleGoogleFields(settings.enabled);
    });
}

function toggleGoogleFields(enabled) {
    const inputs = ['googleDriveApiKey', 'googleDriveFolderLink', 'googleDriveInterval'];
    inputs.forEach(id => {
        document.getElementById(id).style.opacity = enabled ? '1' : '0.5';
        document.getElementById(id).disabled = !enabled;
    });
}

// Автосохранение при вводе текста в поля Google Drive
['googleDriveApiKey', 'googleDriveFolderLink', 'googleDriveInterval'].forEach(id => {
    document.getElementById(id).addEventListener('input', () => {
        const folderLink = document.getElementById('googleDriveFolderLink').value.trim();
        const settings = {
            enabled: document.getElementById('googleDriveEnabled').checked,
            apiKey: document.getElementById('googleDriveApiKey').value.trim(),
            folderLink: folderLink,
            folderId: extractGoogleDriveFolderId(folderLink),
            interval: parseInt(document.getElementById('googleDriveInterval').value) || 30
        };
        chrome.storage.local.set({ [GOOGLE_DRIVE_SETTINGS_KEY]: settings });
    });
});

document.getElementById('googleDriveEnabled').addEventListener('change', (e) => {
    toggleGoogleFields(e.target.checked);
});

document.getElementById('saveGoogleDriveSettings').addEventListener('click', () => {
    const folderLink = document.getElementById('googleDriveFolderLink').value.trim();
    const apiKey = document.getElementById('googleDriveApiKey').value.trim();
    const folderId = extractGoogleDriveFolderId(folderLink);

    if (!apiKey) {
        showGoogleStatus('Ошибка: укажите API ключ', 'error');
        return;
    }

    if (!folderId) {
        showGoogleStatus('Ошибка: не удалось извлечь ID папки. Формат: https://drive.google.com/drive/folders/...', 'error');
        return;
    }

    const settings = {
        enabled: document.getElementById('googleDriveEnabled').checked,
        apiKey: apiKey,
        folderLink: folderLink,
        folderId: folderId,
        interval: parseInt(document.getElementById('googleDriveInterval').value) || 30
    };

    chrome.storage.local.set({ [GOOGLE_DRIVE_SETTINGS_KEY]: settings }, () => {
        showGoogleStatus('Настройки сохранены!', 'success');
        if (settings.enabled) {
            showGoogleStatus('Поиск organaizer.json в папке...', 'info');
            testGoogleDriveConnection(settings);
        }
    });
});

function showGoogleStatus(msg, type) {
    const el = document.getElementById('googleDriveStatus');
    el.textContent = msg;
    el.style.color = type === 'error' ? '#ff6b6b' : type === 'success' ? '#98fb98' : '#ffd700';
    setTimeout(() => { el.textContent = ''; }, 5000);
}

async function testGoogleDriveConnection(settings) {
    try {
        // Ищем файр organaizer.json в указанной папке
        const query = `mimeType = 'application/json' and name = 'organaizer.json' and '${settings.folderId}' in parents and trashed = false`;
        const url = `https://www.googleapis.com/drive/v3/files?q=${encodeURIComponent(query)}&key=${settings.apiKey}&fields=files(id,name,size)`;
        const resp = await fetch(url);

        if (!resp.ok) {
            const err = await resp.json();
            showGoogleStatus('Ошибка API: ' + (err.error?.message || resp.status), 'error');
            return;
        }

        const data = await resp.json();
        if (data.files && data.files.length > 0) {
            const file = data.files[0];
            const size = file.size ? (parseInt(file.size) / 1024).toFixed(1) + ' KB' : 'неизвестно';
            showGoogleStatus(`Найден: organaizer.json (${size})`, 'success');
        } else {
            showGoogleStatus('Файл organaizer.json не найден в папке. Убедитесь, что папка в общем доступе ("для всех, у кого есть ссылка").', 'error');
        }
    } catch (e) {
        showGoogleStatus('Ошибка сети: ' + e.message, 'error');
    }
}

loadGoogleDriveSettings();
