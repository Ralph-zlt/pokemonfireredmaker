# Guia de Compilação — `pokemonfireredmaker`

## Comandos Principais

```bash
# 1. Validar dados e gerar código C sem compilar a ROM
./compilar.sh --check

# 2. Rodar testes automatizados
./ferramentas/testes/rodar.sh

# 3. Compilar a ROM completa (gera ./pokefirered.gba)
./compilar.sh

# 4. Limpar objetos compilados de projeto-c/
./compilar.sh --clean
```

## Dependências de Sistema (Ubuntu/Debian/WSL)
```bash
sudo apt update
sudo apt install -y build-essential binutils-arm-none-eabi libpng-dev zlib1g-dev python3
```
O compilador `agbcc` fica em `projeto-c/tools/agbcc/`. Caso precise compilá-lo e instalá-lo a partir da fonte oficial [`pret/agbcc`](https://github.com/pret/agbcc):

```bash
git clone https://github.com/pret/agbcc.git
cd agbcc
./build.sh
./install.sh /caminho/para/pokemonfireredmaker/projeto-c
```
