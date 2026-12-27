import './index.css'
import './styles/doublet-theme.css'

import { createApp } from 'vue'
import { createPinia } from 'pinia'
import App from './App.vue'
import router from './router'
import translationPlugin from './translation'
import { initTechBlink } from './utils/techBlink'
import DoubleTDatePicker from './components/Controls/DoubleTDatePicker.vue'
import UserPicker from './components/Controls/UserPicker.vue'

import {
  FrappeUI,
  Button,
  Input,
  TextInput,
  FormControl,
  ErrorMessage,
  Dialog,
  Alert,
  Badge,
  Tooltip,
  FeatherIcon,
  setConfig,
  frappeRequest,
  initSocket,
} from 'frappe-ui'

setConfig('resourceFetcher', frappeRequest)
setConfig('translatedMessages', window.translated_messages || {})

if (typeof document !== 'undefined' && window.lang) {
  document.documentElement.lang = String(window.lang)
}

const app = createApp(App)
const pinia = createPinia()

app.use(pinia)
app.use(FrappeUI)
app.use(router)
app.use(translationPlugin)

if (window.site_name) {
  app.config.globalProperties.$socket = initSocket({ port: window.socketio_port })
}

const globalComponents = {
  Button,
  TextInput,
  Input,
  FormControl,
  ErrorMessage,
  Dialog,
  Alert,
  Badge,
  Tooltip,
  FeatherIcon,
  DoubleTDatePicker,
  UserPicker,
}

for (const key in globalComponents) {
  app.component(key, globalComponents[key])
}

initTechBlink()
app.mount('#app')
