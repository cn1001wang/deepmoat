import ElementPlus from 'element-plus'
import { createApp } from 'vue'

import App from './App.vue'
import router from './router'
import './style.scss'
import 'element-plus/dist/index.css'
import 'uno.css'

createApp(App)
  .use(ElementPlus)
  .use(router)
  .mount('#app')
