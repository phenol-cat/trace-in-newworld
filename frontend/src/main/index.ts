import { app, shell, BrowserWindow, ipcMain, Tray, Menu, nativeImage } from 'electron'
import { join } from 'path'
import { electronApp, optimizer, is } from '@electron-toolkit/utils'
import icon from '../../resources/icon.png?asset'

// --- 全局状态声明 ---
let mainWindow: BrowserWindow | null = null
let tray: Tray | null = null
// 核心标志位：指示当前是“隐藏至托盘”还是“彻底结束进程”
let isQuiting = false 

function createWindow(): void {
  mainWindow = new BrowserWindow({
    width: 1200,
    height: 670,
    show: false,
    autoHideMenuBar: true,
    ...(process.platform === 'linux' ? { icon } : {}),
    webPreferences: {
      preload: join(__dirname, '../preload/index.js'),
      sandbox: false
    }
  })

  mainWindow.on('ready-to-show', () => {
    mainWindow?.show()
  })

  // 🌟 关键拦截 1：拦截系统默认的关闭行为
  mainWindow.on('close', (event) => {
    if (!isQuiting) {
      // 如果不是真正的退出，阻止默认销毁窗口的行为
      event.preventDefault()
      // 仅隐藏窗口
      mainWindow?.hide()
    }
    // 如果 isQuiting 为 true，则放行，真正销毁窗口
  })

  mainWindow.webContents.setWindowOpenHandler((details) => {
    shell.openExternal(details.url)
    return { action: 'deny' }
  })

  if (is.dev && process.env['ELECTRON_RENDERER_URL']) {
    mainWindow.loadURL(process.env['ELECTRON_RENDERER_URL'])
  } else {
    mainWindow.loadFile(join(__dirname, '../renderer/index.html'))
  }
}

// 🌟 新增模块：创建系统托盘
function createTray() {
  // 从本地路径加载图标 (注意：打包后路径可能需微调，开发环境下通常是这个路径)
  const trayIcon = nativeImage.createFromPath(join(__dirname, '../../resources/icon.png'))
  tray = new Tray(trayIcon)
  
  tray.setToolTip('Trace In Newworld')

  // 构建托盘右键菜单
  const contextMenu = Menu.buildFromTemplate([
    { 
      label: '退出', 
      click: () => {
        isQuiting = true 
        app.quit()       // 触发全局退出
      } 
    }
  ])
  tray.setContextMenu(contextMenu)

  // 监听托盘左键点击：显隐切换
  tray.on('click', () => {
    if (mainWindow?.isVisible()) {
      mainWindow?.hide()
    } else {
      mainWindow?.show()
    }
  })
}

// --- App 生命周期钩子 ---
app.whenReady().then(() => {
  electronApp.setAppUserModelId('com.electron')

  app.on('browser-window-created', (_, window) => {
    optimizer.watchWindowShortcuts(window)
  })

  ipcMain.on('ping', () => console.log('pong'))

  // 初始化主窗口
  createWindow()
  
  // 🌟 初始化系统托盘
  createTray()

  // 🌟 如果你前端写了自定义的无边框关闭按钮，需要在这里接收信号
  ipcMain.on('window-close', () => {
    if (!isQuiting) mainWindow?.hide()
  })
  
  ipcMain.on('window-minimize', () => {
    mainWindow?.minimize()
  })

  app.on('activate', function () {
    if (BrowserWindow.getAllWindows().length === 0) createWindow()
  })
})

// --- 进程退出处理 ---
app.on('window-all-closed', () => {
  if (process.platform !== 'darwin') {
    app.quit()
  }
})