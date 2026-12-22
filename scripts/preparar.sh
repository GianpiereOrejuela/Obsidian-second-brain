#!/usr/bin/env bash
# Prepara esta máquina para aprender de videos. Se puede repetir: solo hace lo que falte.
# Uso: bash scripts/preparar.sh [--si] [--audio] [--global]
# Con --global, además enlaza las skills del repo para usarlas desde cualquier proyecto.
# Sale con 0 si queda listo, 1 si no se hizo algo y 2 si falta un programa.
set -euo pipefail
umask 077

# Versiones fijadas: cambiar una es decidirlo aquí.
YT_DLP=2026.12.12
WHISPER=20250625
CLAUDETUBE_URL=https://github.com/moazessam376-dev/claudetube
CLAUDETUBE_COMMIT=1c4c890b337b22e1133f7219d280e9fdd4a3f6f8

morir() {
    echo "$1" >&2
    exit 1
}

si=no
audio=no
global=no
for opcion in "$@"; do
    case "$opcion" in
        --si) si=si ;;
        --audio) audio=si ;;
        --global) global=si ;;
        *) morir "uso: bash scripts/preparar.sh [--si] [--audio] [--global]" ;;
    esac
done

faltan=no
pide() {
    command -v "$1" >/dev/null 2>&1 && return
    echo "falta $1: $2" >&2
    faltan=si
}
pide git "apt install git · brew install git"
pide ffmpeg "apt install ffmpeg · brew install ffmpeg"
pide uv "brew install uv · https://docs.astral.sh/uv/getting-started/installation/"
pide node "apt install nodejs · brew install node"
pide claude "https://code.claude.com/docs/en/setup"
if [ "$faltan" = si ]; then
    echo "Instala lo que falta y vuelve a ejecutar esto. No se cambió nada." >&2
    exit 2
fi

raiz=$(cd "$(dirname "$0")/.." && pwd -P)
datos=${APRENDER_DIR:-$HOME/.local/share/aprender}
datos=${datos/#\~/$HOME}
config=$datos/config/yt-dlp/config
claudetube=$datos/claudetube
privadas=$datos/privadas.txt

# Un enlace a un worktree secundario se queda roto al borrarlo: solo se enlaza desde la copia principal.
if [ "$global" = si ] && git -C "$raiz" rev-parse --git-dir >/dev/null 2>&1; then
    propio=$(git -C "$raiz" rev-parse --absolute-git-dir)
    comun=$(cd "$raiz" && cd "$(git rev-parse --git-common-dir)" && pwd -P)
    [ "$propio" = "$comun" ] ||
        morir "$raiz es un worktree de git: usa --global desde la copia principal del repo. No se cambió nada."
fi

# Primero se mira todo y no se toca nada: así se puede decir qué se va a hacer.
plan=()

carpeta=no
if [ ! -d "$datos" ] || [ -z "$(find "$datos/." -prune -perm 700)" ]; then
    carpeta=si
    plan+=("crear la carpeta de datos, solo para tu usuario (permisos 700)")
fi

venv=no
if [ "$("$datos/venv/bin/yt-dlp" --version 2>/dev/null || true)" != "$YT_DLP" ]; then
    venv=si
    plan+=("instalar yt-dlp $YT_DLP en venv/")
# -I y -B: que no importe nada de la carpeta actual ni escriba mientras solo se está mirando.
elif ! "$datos/venv/bin/python" -I -B -c 'import yt_dlp_ejs' 2>/dev/null; then
    venv=si
    plan+=("añadir a yt-dlp $YT_DLP el componente extra que le falta (yt-dlp[default]), en venv/")
fi

ajuste=no
if ! grep -qxe '--js-runtimes node' "$config" 2>/dev/null; then
    ajuste=si
    plan+=("decirle a yt-dlp que use node, en config/yt-dlp/config")
fi

clon=no
if [ ! -e "$claudetube" ] && [ ! -L "$claudetube" ]; then
    clon=nuevo
    plan+=("clonar claudetube ($CLAUDETUBE_URL) en claudetube/, commit $CLAUDETUBE_COMMIT")
else
    [ -e "$claudetube/.git" ] || morir "$claudetube ya existe y no es un clon de git: no lo toco. Muévelo y repite."
    if [ "$(git -C "$claudetube" rev-parse HEAD)" != "$CLAUDETUBE_COMMIT" ]; then
        [ -z "$(git -C "$claudetube" status --porcelain --untracked-files=no)" ] ||
            morir "claudetube tiene cambios tuyos en $claudetube: no lo toco. Guárdalos y repite."
        clon=mover
        plan+=("llevar claudetube/ al commit $CLAUDETUBE_COMMIT")
    fi
fi

lista=no
if [ ! -e "$privadas" ] && [ ! -L "$privadas" ]; then
    lista=si
    plan+=("crear privadas.txt, tu lista de palabras que nunca se publican")
fi

whisper=no
if [ "$audio" = si ] && [ ! -x "$datos/whisper/bin/whisper" ]; then
    whisper=si
    plan+=("instalar Whisper $WHISPER en whisper/ (descarga varios gigas)")
fi

hooks=no
if ! git -C "$raiz" rev-parse --git-dir >/dev/null 2>&1; then
    echo "Aviso: $raiz no es un repositorio de git: no se activa el control antes del push." >&2
else
    actual=$(git -C "$raiz" config --get core.hooksPath || true)
    if [ -z "$actual" ]; then
        hooks=si
        plan+=("activar el control antes del push de este repo (core.hooksPath=.githooks)")
    elif [ "$actual" != .githooks ]; then
        echo "Aviso: core.hooksPath ya vale «$actual» y no lo cambio. El control antes del push no está activo." >&2
    fi
fi

enlazar=()
ocupadas=no
if [ "$global" = si ]; then
    destino_skills=${CLAUDE_CONFIG_DIR:-$HOME/.claude}/skills
    for skill in "$raiz"/.claude/skills/*/; do
        [ -d "$skill" ] || continue
        skill=${skill%/}
        enlace=$destino_skills/${skill##*/}
        if [ -L "$enlace" ] && [ "$enlace" -ef "$skill" ]; then
            continue
        elif [ -e "$enlace" ] || [ -L "$enlace" ]; then
            ocupadas=si
            echo "Aviso: ya hay algo en $enlace y no lo piso. Esa skill queda sin enlazar: muévelo y repite." >&2
        else
            enlazar+=("$skill")
            plan+=("enlazar $enlace a la skill de este repo, para usarla desde cualquier proyecto")
        fi
    done
fi

avisar_lista() {
    if [ -f "$privadas" ] && ! grep -qvE '^[[:space:]]*(#|$)' "$privadas"; then
        echo "Aviso: $privadas está vacía y así no se publica nada. Ábrela y añade tus palabras privadas."
    fi
}

# acabar <mensaje>: con alguna skill sin enlazar no se da por listo.
acabar() {
    if [ "$ocupadas" = no ]; then
        echo "$1"
    fi
    avisar_lista
    if [ "$ocupadas" = si ]; then
        exit 1
    fi
    exit 0
}

if [ ${#plan[@]} -eq 0 ]; then
    acabar "Todo listo en $datos."
fi

echo "Voy a hacer esto en $datos:"
printf '  - %s\n' "${plan[@]}"
if [ "$si" = no ]; then
    printf '¿Sigo? [s/N] '
    read -r respuesta || respuesta=""
    case "$respuesta" in
        s | S | si | Si | sí | Sí) ;;
        *)
            echo
            morir "No se cambió nada."
            ;;
    esac
fi

if [ "$carpeta" = si ]; then
    mkdir -p "$datos"
    chmod 700 "$datos"
fi

# instalar <entorno> <paquete> <nombre>: si el entorno es nuevo y la instalación falla, no queda a medias.
instalar() {
    local entorno=$1 nuevo=no
    [ -e "$entorno" ] || nuevo=si
    if { [ -e "$entorno/bin/python" ] || uv venv -q "$entorno"; } &&
        uv pip install -q --python "$entorno/bin/python" "$2"; then
        return
    fi
    if [ "$nuevo" = si ]; then
        rm -rf "$entorno"
    fi
    morir "no se pudo instalar $3 (el motivo está arriba). Vuelve a ejecutar cuando lo arregles."
}

# El extra «default» trae el componente que yt-dlp necesita para usar node con YouTube.
if [ "$venv" = si ]; then
    instalar "$datos/venv" "yt-dlp[default]==$YT_DLP" yt-dlp
fi

if [ "$ajuste" = si ]; then
    mkdir -p "$(dirname "$config")"
    # Si el archivo no acaba en salto de línea, la opción quedaría pegada a la última.
    if [ -s "$config" ] && [ -n "$(tail -c 1 "$config")" ]; then
        echo >>"$config"
    fi
    echo '--js-runtimes node' >>"$config"
fi

if [ "$clon" = nuevo ]; then
    temporal=$datos/.claudetube.nuevo.$$
    trap 'rm -rf "$temporal"' EXIT
    git clone -q "$CLAUDETUBE_URL" "$temporal" && git -C "$temporal" checkout -q --detach "$CLAUDETUBE_COMMIT" ||
        morir "no se pudo clonar claudetube en su commit: revisa la red y repite."
    mv "$temporal" "$claudetube"
elif [ "$clon" = mover ]; then
    git -C "$claudetube" fetch -q origin && git -C "$claudetube" checkout -q --detach "$CLAUDETUBE_COMMIT" ||
        morir "no se pudo llevar claudetube a su commit: revisa la red y repite."
fi

if [ "$lista" = si ]; then
    cat >"$privadas" <<'FIN'
# Palabras que nunca deben salir de este equipo: una por línea, sin distinguir mayúsculas ni acentos.
# Por ejemplo: nombres de clientes, de proyectos, de personas, dominios o nombres de tus máquinas.
# Se buscan tal cual: «Cliente Ficticio» y «cliente-ficticio» van en dos líneas.
# Mientras no haya ninguna palabra, no se puede publicar ninguna nota.
FIN
fi

if [ "$whisper" = si ]; then
    instalar "$datos/whisper" "openai-whisper==$WHISPER" Whisper
fi

if [ "$hooks" = si ]; then
    git -C "$raiz" config core.hooksPath .githooks
fi

if [ ${#enlazar[@]} -gt 0 ]; then
    mkdir -p "$destino_skills"
    for skill in "${enlazar[@]}"; do
        ln -s "$skill" "$destino_skills/"
    done
fi

acabar "Listo."
