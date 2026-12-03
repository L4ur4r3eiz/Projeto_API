const API = 'http://127.0.0.1:8000'
const formLogin = document.getElementById('form-login')

formLogin?.addEventListener('submit', async (e) => {
  e.preventDefault()

  const dados = {
    email: document.getElementById('email').value,
    senha: document.getElementById('senha').value
  }

  try {
    const resposta = await fetch(`${API}/login`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(dados)
    })

    const resultado = await resposta.json()

    if (resposta.ok && resultado.access_token) {
      const tipo = obterTipoUsuario(resultado.access_token)
      if (!tipo) {
        alert('Não foi possível identificar o perfil do usuário.')
        return
      }

      localStorage.setItem('token', resultado.access_token)
      localStorage.setItem('tipo', tipo)
      window.location.href = 'dashboard.html'
    } else {
      alert('Erro ao entrar: ' + (resultado.detail || resultado.erro || 'Resposta inválida da API'))
    }
  } catch (erro) {
    console.error('Falha ao conectar à API:', erro)
    alert('Não foi possível conectar à API. Verifique se o servidor está ligado.')
  }
})