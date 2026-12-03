// ============================================================
// js/auth.js — Funções compartilhadas de autenticação
// ============================================================

// ─── Bloqueia a página se não tiver um token guardado ───
function obterTipoUsuario(token = localStorage.getItem('token')) {
  if (!token) return null

  try {
    const partes = token.split('.')
    if (partes.length !== 3 || !partes[1]) return null

    const base64 = partes[1].replace(/-/g, '+').replace(/_/g, '/')
    const payloadCodificado = base64.padEnd(base64.length + (4 - base64.length % 4) % 4, '=')
    const payload = JSON.parse(atob(payloadCodificado))

    return ['admin', 'funcionario'].includes(payload.tipo) ? payload.tipo : null
  } catch (erro) {
    console.error('Não foi possível ler o perfil do token:', erro)
    return null
  }
}

function aplicarControleDeAcesso(tipo) {
  const linksAdministrativos = document.querySelectorAll(
    'a[href="tatuadores.html"], a[href="senioridade.html"], a[href="estilos.html"], a[href="cadastro.html"]'
  )

  linksAdministrativos.forEach((link) => {
    link.style.display = tipo === 'admin' ? '' : 'none'
  })
}

function protegerPagina(permitirCadastroPublico = false) {
  const token = localStorage.getItem('token')
  const paginaAtual = window.location.pathname.split('/').pop().toLowerCase()

  if (paginaAtual === 'login.html') {
    return true
  }

  if (!token && permitirCadastroPublico && window.location.pathname.endsWith('/cadastro.html')) {
    return true
  }

  if (!token) {
    localStorage.removeItem('tipo')
    window.location.href = 'login.html'
    return false
  }

  const tipo = obterTipoUsuario(token)
  if (!tipo) {
    localStorage.removeItem('token')
    localStorage.removeItem('tipo')
    window.location.href = 'login.html'
    return false
  }

  localStorage.setItem('tipo', tipo)

  const paginasAdministrativas = ['cadastro.html', 'senioridade.html', 'estilos.html', 'tatuadores.html']
  if (tipo !== 'admin' && paginasAdministrativas.includes(paginaAtual)) {
    document.body.hidden = true
    window.location.replace('dashboard.html')
    return false
  }

  aplicarControleDeAcesso(tipo)
  return true
}

// ─── Faz um fetch normal, mas já anexando o token no cabeçalho ───
async function fetchAutenticado(url, opcoes = {}) {
  const token = localStorage.getItem('token')
  const headers = { ...opcoes.headers }

  if (!token) {
    window.location.href = 'login.html'
    throw new Error('Sessão não autenticada')
  }

  headers.Authorization = `Bearer ${token}`
  const resposta = await fetch(url, { ...opcoes, headers })

  if (resposta.status === 401) {
    localStorage.removeItem('token')
    localStorage.removeItem('tipo')
    window.location.href = 'login.html'
  } else if (resposta.status === 403) {
    window.location.href = 'dashboard.html'
  }

  return resposta
}

function sair() {
  localStorage.removeItem('token')
  localStorage.removeItem('tipo')
  window.location.href = 'login.html'
}

document.addEventListener('DOMContentLoaded', () => {
  protegerPagina()
  aplicarControleDeAcesso(obterTipoUsuario())
})
