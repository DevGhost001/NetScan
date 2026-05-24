# NetScan 🛡️ — Python Network Mapping Tool

> Ferramenta de mapeamento de redes com integração ao **Nmap**, detecção de S.O., análise de portas e geração de relatórios interativos em HTML.

---

## ✨ Funcionalidades

- **Integração completa com Nmap** via `python-nmap`
- **7 perfis de varredura** prontos (quick, standard, stealth, os, aggressive, vuln, udp)
- **Detecção de Sistema Operacional** com percentual de precisão
- **Detecção de serviço/versão** em cada porta aberta
- **Suporte a scripts NSE** (ex: vulnerabilidades)
- **Relatório HTML auto-contido** — dark theme, interativo, sem dependências externas
  - Filtro por IP, hostname, OS, porta ou serviço
  - Cards expansíveis por host
  - Barra de estatísticas (hosts up/down, portas abertas, OS detectados)
- **CLI completa** com argparse

---

## 📦 Pré-requisitos

```bash
# Instalar o nmap no sistema
sudo apt install nmap          # Debian/Ubuntu
sudo dnf install nmap          # Fedora/RHEL
sudo pacman -S nmap            # Arch Linux
brew install nmap              # macOS
```

```bash
# Instalar dependências Python
pip install -r requirements.txt
```

---

## 🚀 Uso

```
python main.py [opções] <alvo>
```

### Argumentos

| Argumento | Descrição |
|-----------|-----------|
| `target` | IP, range CIDR, hostname ou range nmap |
| `-p`, `--profile` | Perfil de varredura (padrão: `standard`) |
| `-o`, `--output` | Caminho do relatório HTML de saída |
| `--ports` | Portas customizadas (ex. `22,80,443` ou `1-1024`) |
| `--no-os` | Desativar detecção de S.O. |
| `--extra-args` | Flags nmap adicionais |
| `--no-report` | Apenas saída no terminal, sem HTML |
| `--open-browser` | Abrir o relatório no navegador ao final |
| `--list-profiles` | Listar perfis disponíveis |

---

## 📋 Perfis de Varredura

| Perfil | Descrição | Flags nmap |
|--------|-----------|------------|
| `quick` | Top 100 portas, rápido | `-T4 -F` |
| `standard` | Varredura completa + versão | `-T4 -sV -sC -p-` |
| `stealth` | SYN scan lento e discreto | `-T2 -sS -sV` |
| `os` | Detecção de S.O. + serviços | `-T4 -O -sV` |
| `aggressive` | Completo: OS, versão, scripts | `-T4 -A -p-` |
| `vuln` | Scripts de vulnerabilidade NSE | `-T4 --script=vuln` |
| `udp` | Top 100 portas UDP | `-sU -T4 --top-ports 100` |

---

## 💡 Exemplos

```bash
# Varredura rápida de um host
python main.py 192.168.1.1

# Varredura completa de uma rede com relatório customizado
sudo python main.py 192.168.1.0/24 -p standard -o relatorios/rede_local.html

# Detecção de S.O. em um host específico
sudo python main.py 10.0.0.1 -p os

# Scan agressivo com abertura automática do relatório
sudo python main.py scanme.nmap.org -p aggressive --open-browser

# Scan de portas específicas sem detecção de OS
python main.py 192.168.1.100 --ports 22,80,443,8080 --no-os

# Scan de vulnerabilidades
sudo python main.py 192.168.1.1 -p vuln -o reports/vuln_scan.html

# Apenas saída no terminal (sem HTML)
python main.py 192.168.1.1 -p quick --no-report

# Listar todos os perfis
python main.py --list-profiles
```

---

## 📁 Estrutura do Projeto

```
NetScan/
├── main.py          # CLI entrypoint
├── scanner.py       # Módulo de varredura (nmap wrapper)
├── report.py        # Gerador de relatório HTML
├── requirements.txt # Dependências Python
├── reports/         # Relatórios gerados (criado automaticamente)
└── README.md        # Este arquivo
```

---

## ⚠️ Permissões

Algumas funcionalidades requerem privilégios de root/sudo:

- Detecção de S.O. (`-O`)
- SYN scan furtivo (`-sS`)
- Scan UDP (`-sU`)

```bash
sudo python main.py <alvo> -p os
```

Use `--no-os` para varreduras sem privilégios de root.

---

## 📄 Licença

MIT License — use, modifique e distribua livremente.
