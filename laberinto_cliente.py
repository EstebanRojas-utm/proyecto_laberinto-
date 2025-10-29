import pygame
import requests
import sys
import os

# --- 1. Configuración ---
TAMANO_CELDA_BASE = 60 # Tamaño base de la celda
API_URL = "http://localhost:8000" # Apunta al servidor Haskell

# Colores (¡NUEVOS TONOS DE VERDE!)
COLOR_FONDO_VENTANA = (20, 20, 20)
COLOR_1 = (55, 90, 115)  # Verde más oscuro
COLOR_2 = (148, 163,176) # Verde un poco más claro
COLOR_PARED = (24, 27, 33)        # Gris para las paredes (se mantiene)
COLOR_JUGADOR = (255, 0, 0)          # Placeholder del gato (si no hay imagen)
COLOR_FINAL = (0, 0, 255)            # Placeholder del ratón (si no hay imagen)
COLOR_CAMINO = (255, 255, 0, 150)    # Amarillo semi-transparente para la solución
COLOR_TEXTO = (255, 255, 255)        # Texto blanco
COLOR_HUD_FONDO = (30, 30, 30)       # Fondo oscuro para el HUD
COLOR_HUD_BORDE = (70, 70, 70)       # Borde del HUD
COLOR_BOTON_SALIR = (200, 50, 50)    # Rojo para el botón de salir
COLOR_BOTON_TEXTO = (255, 255, 255)  # Texto del botón blanco

# Rutas de las imágenes
RUTA_GATO = "gato.png"
RUTA_RATON = "raton.png"

# --- 2. Funciones de Comunicación con la API (Haskell) ---

def obtener_estado():
    try:
        r = requests.get(f"{API_URL}/estado")
        r.raise_for_status()
        return r.json()
    except Exception as e:
        print(f"Error al conectar con el servidor Haskell: {e}", file=sys.stderr)
        return None

def enviar_movimiento(direccion):
    try:
        r = requests.post(f"{API_URL}/mover", json={"dir": direccion})
        r.raise_for_status()
        return r.json()
    except Exception as e:
        print(f"Error al enviar movimiento: {e}", file=sys.stderr)
        return None

def pedir_solucion():
    try:
        r = requests.get(f"{API_URL}/resolver")
        r.raise_for_status()
        return r.json().get('solucion', [])
    except Exception as e:
        print(f"Error al pedir solución: {e}", file=sys.stderr)
        return []

def nuevo_juego():
    try:
        r = requests.get(f"{API_URL}/nuevo")
        r.raise_for_status()
        return r.json()
    except Exception as e:
        print(f"Error al crear nuevo juego: {e}", file=sys.stderr)
        return None

# --- 3. Funciones de Dibujado y Elementos UI (Pygame) ---

gato_img = None
raton_img = None

def cargar_y_escalar_imagenes(tamano_celda):
    global gato_img, raton_img
    
    # Factor de escala para las imágenes (un poco más grandes)
    escala_gato = 1 
    escala_raton = 1

    # Cargar y escalar gato
    if os.path.exists(RUTA_GATO):
        gato_img = pygame.image.load(RUTA_GATO).convert_alpha()
        gato_img = pygame.transform.scale(gato_img, (int(tamano_celda * escala_gato), int(tamano_celda * escala_gato)))
    else:
        # Placeholder si la imagen no existe
        gato_img = pygame.Surface((int(tamano_celda * escala_gato), int(tamano_celda * escala_gato)), pygame.SRCALPHA)
        pygame.draw.circle(gato_img, COLOR_JUGADOR, (int(tamano_celda * escala_gato * 0.5), int(tamano_celda * escala_gato * 0.5)), int(tamano_celda * escala_gato * 0.4))
        if 'gato_warning' not in globals(): # Mostrar advertencia una sola vez
            print(f"Advertencia: No se encontró la imagen '{RUTA_GATO}'. Usando placeholder.", file=sys.stderr)
            globals()['gato_warning'] = True

    # Cargar y escalar ratón
    if os.path.exists(RUTA_RATON):
        raton_img = pygame.image.load(RUTA_RATON).convert_alpha()
        raton_img = pygame.transform.scale(raton_img, (int(tamano_celda * escala_raton), int(tamano_celda * escala_raton)))
    else:
        # Placeholder si la imagen no existe
        raton_img = pygame.Surface((int(tamano_celda * escala_raton), int(tamano_celda * escala_raton)), pygame.SRCALPHA)
        pygame.draw.rect(raton_img, COLOR_FINAL, (0, 0, int(tamano_celda * escala_raton), int(tamano_celda * escala_raton)))
        if 'raton_warning' not in globals(): # Mostrar advertencia una sola vez
            print(f"Advertencia: No se encontró la imagen '{RUTA_RATON}'. Usando placeholder.", file=sys.stderr)
            globals()['raton_warning'] = True


def dibujar_laberinto(screen, estado, tamano_celda_actual):
    if not estado: return
    tam_f, tam_c = estado['tamano']
    
    for f in range(1, tam_f + 1):
        for c in range(1, tam_c + 1):
            rect = ( (c-1) * tamano_celda_actual, (f-1) * tamano_celda_actual, tamano_celda_actual, tamano_celda_actual )
            
            # NUEVOS COLORES DE CASILLAS
            if [f, c] in estado['paredes']:
                pygame.draw.rect(screen, COLOR_PARED, rect)
            elif (f + c) % 2 == 0: # Para un efecto de tablero de ajedrez
                pygame.draw.rect(screen, COLOR_1, rect)
            else:
                pygame.draw.rect(screen, COLOR_2, rect)

            pygame.draw.rect(screen, COLOR_HUD_BORDE, rect, 1) # Borde de las casillas

    # Dibujar la meta (ratón)
    if raton_img:
        f_final, c_final = estado['final']
        img_rect = raton_img.get_rect(center=((c_final - 0.5) * tamano_celda_actual, (f_final - 0.5) * tamano_celda_actual))
        screen.blit(raton_img, img_rect)
    else: # Placeholder
        f_final, c_final = estado['final']
        rect_final = ( (c_final-1) * tamano_celda_actual, (f_final-1) * tamano_celda_actual, tamano_celda_actual, tamano_celda_actual )
        pygame.draw.rect(screen, COLOR_FINAL, rect_final)

    # Dibujar al jugador (gato)
    if gato_img:
        f_jugador, c_jugador = estado['posicion']
        img_rect = gato_img.get_rect(center=((c_jugador - 0.5) * tamano_celda_actual, (f_jugador - 0.5) * tamano_celda_actual))
        screen.blit(gato_img, img_rect)
    else: # Placeholder
        f_jugador, c_jugador = estado['posicion']
        centro_x = int((c_jugador - 0.5) * tamano_celda_actual)
        centro_y = int((f_jugador - 0.5) * tamano_celda_actual)
        radio = int(tamano_celda_actual / 3)
        pygame.draw.circle(screen, COLOR_JUGADOR, (centro_x, centro_y), radio)


def dibujar_solucion(screen, solucion, tamano_celda_actual):
    if not solucion or len(solucion) < 2: return
    
    # Dibujar líneas del camino
    for i in range(len(solucion) - 1):
        f1, c1 = solucion[i]
        f2, c2 = solucion[i+1]
        p1 = (int((c1 - 0.5) * tamano_celda_actual), int((f1 - 0.5) * tamano_celda_actual))
        p2 = (int((c2 - 0.5) * tamano_celda_actual), int((f2 - 0.5) * tamano_celda_actual))
        pygame.draw.line(screen, COLOR_CAMINO, p1, p2, int(tamano_celda_actual / 8))

    # Opcional: dibujar puntos en cada paso del camino
    for (f, c) in solucion:
        centro_x = int((c - 0.5) * tamano_celda_actual)
        centro_y = int((f - 0.5) * tamano_celda_actual)
        radio = int(tamano_celda_actual / 10)
        pygame.draw.circle(screen, COLOR_CAMINO, (centro_x, centro_y), radio)


def dibujar_hud(screen, estado, font_hud, font_small, ancho_ventana, alto_hud, alto_juego, mensaje_estado):
    if not estado: return

    # Fondo oscuro para el HUD
    pygame.draw.rect(screen, COLOR_HUD_FONDO, (0, 0, ancho_ventana, alto_hud))
    pygame.draw.line(screen, COLOR_HUD_BORDE, (0, alto_hud), (ancho_ventana, alto_hud), 2)

    # Nivel/Score (Izquierda)
    score_texto = f"Nivel: {estado['score'] + 1}"
    score_surf = font_hud.render(score_texto, True, COLOR_TEXTO)
    screen.blit(score_surf, (10, (alto_hud - score_surf.get_height()) // 2))

    # Mensaje de estado (Centro)
    if mensaje_estado:
        mensaje_surf = font_hud.render(mensaje_estado, True, COLOR_TEXTO)
        mensaje_rect = mensaje_surf.get_rect(center=(ancho_ventana // 2, (alto_hud - mensaje_surf.get_height()) // 2))
        screen.blit(mensaje_surf, mensaje_rect)

    # Instrucciones (Derecha)
    instrucciones = "[N]uevo | [S]olver | Flechas"
    inst_surf = font_small.render(instrucciones, True, COLOR_TEXTO)
    inst_rect = inst_surf.get_rect(right=ancho_ventana - 10, top=(alto_hud - inst_surf.get_height()) // 2)
    screen.blit(inst_surf, inst_rect)

    # Botón de Salir (Barra inferior)
    # Ajustamos la posición para que esté en la barra inferior (alto_juego + alto_hud)
    boton_salir_rect = pygame.Rect(ancho_ventana - 120, alto_juego + alto_hud + 10, 100, 30)
    pygame.draw.rect(screen, COLOR_BOTON_SALIR, boton_salir_rect, border_radius=5)
    salir_texto_surf = font_small.render("SALIR", True, COLOR_BOTON_TEXTO)
    salir_texto_rect = salir_texto_surf.get_rect(center=boton_salir_rect.center)
    screen.blit(salir_texto_surf, salir_texto_rect)
    return boton_salir_rect

# --- 4. Bucle Principal del Juego ---

def main():
    pygame.init()
    
    estado_juego = nuevo_juego()
    if not estado_juego:
        print("No se pudo iniciar el juego. ¿Está el servidor de Haskell corriendo?", file=sys.stderr)
        pygame.quit()
        sys.exit()

    tam_f, tam_c = estado_juego['tamano']
    
    # Definir alturas de UI
    hud_alto = 50
    barra_inferior_alto = 50
    
    # Calcular tamaños iniciales basados en TAMANO_CELDA_BASE
    # Esto asegura que tamano_celda_actual tenga un valor inicial válido
    tamano_celda_actual = TAMANO_CELDA_BASE 
    ancho_juego = tam_c * tamano_celda_actual
    alto_juego = tam_f * tamano_celda_actual
    
    ancho_ventana = ancho_juego
    alto_ventana = alto_juego + hud_alto + barra_inferior_alto

    screen = pygame.display.set_mode((ancho_ventana, alto_ventana), pygame.RESIZABLE)
    pygame.display.set_caption("Laberinto (Cliente Python) --- Cerebro en Haskell")

    font_hud = pygame.font.SysFont('Arial', 24, bold=True)
    font_small = pygame.font.SysFont('Arial', 18)

    # Cargar y escalar imágenes una única vez al inicio
    cargar_y_escalar_imagenes(tamano_celda_actual)

    camino_solucion = []
    mensaje_estado = ""
    clock = pygame.time.Clock()
    running = True

    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            
            if event.type == pygame.VIDEORESIZE:
                # Recalcular el tamaño de las celdas y la ventana al redimensionar
                tam_f, tam_c = estado_juego['tamano']
                ancho_nuevo, alto_nuevo = event.w, event.h
                
                # Calcular el nuevo tamaño de celda para que todo el laberinto quepa
                # Se resta el espacio del HUD y la barra inferior
                tamano_celda_x = ancho_nuevo // tam_c
                tamano_celda_y = (alto_nuevo - hud_alto - barra_inferior_alto) // tam_f
                tamano_celda_actual = min(tamano_celda_x, tamano_celda_y)
                
                # Asegurarse de que el tamaño de celda no sea cero o negativo
                if tamano_celda_actual <= 0:
                    tamano_celda_actual = 1 # Tamaño mínimo para evitar división por cero
                
                ancho_juego = tam_c * tamano_celda_actual
                alto_juego = tam_f * tamano_celda_actual
                
                ancho_ventana = max(ancho_juego, 300) # Mínimo 300 de ancho para el HUD
                alto_ventana = alto_juego + hud_alto + barra_inferior_alto
                
                screen = pygame.display.set_mode((ancho_ventana, alto_ventana), pygame.RESIZABLE)
                cargar_y_escalar_imagenes(tamano_celda_actual) # Recargar y escalar imágenes
                
            if event.type == pygame.MOUSEBUTTONDOWN:
                if event.button == 1: # Click izquierdo
                    # El rectángulo del botón SALIR se calcula en dibujar_hud
                    # Necesitamos calcularlo aquí para la detección de clics
                    boton_salir_rect = pygame.Rect(ancho_ventana - 120, alto_juego + hud_alto + 10, 100, 30)
                    if boton_salir_rect.collidepoint(event.pos):
                        running = False

            if event.type == pygame.KEYDOWN:
                nueva_dir = None
                if event.key == pygame.K_UP: nueva_dir = 'n'
                elif event.key == pygame.K_DOWN: nueva_dir = 's'
                elif event.key == pygame.K_LEFT: nueva_dir = 'o'
                elif event.key == pygame.K_RIGHT: nueva_dir = 'e'
                elif event.key == pygame.K_s: # Resolver
                    camino_solucion = pedir_solucion()
                    if camino_solucion:
                        mensaje_estado = "Solucion encontrada!"
                    else:
                        mensaje_estado = "No se encontro solucion (o ya estas en la meta)."
                elif event.key == pygame.K_n: # Nuevo juego
                    estado_juego = nuevo_juego()
                    camino_solucion = []
                    mensaje_estado = "¡Nuevo juego!"
                    # Al iniciar un nuevo juego, el tamaño del laberinto puede cambiar.
                    # Recalculamos el tamaño de la ventana y de las celdas a la BASE.
                    tam_f, tam_c = estado_juego['tamano']
                    ancho_juego = tam_c * TAMANO_CELDA_BASE
                    alto_juego = tam_f * TAMANO_CELDA_BASE
                    ancho_ventana = ancho_juego
                    alto_ventana = alto_juego + hud_alto + barra_inferior_alto
                    screen = pygame.display.set_mode((ancho_ventana, alto_ventana), pygame.RESIZABLE)
                    tamano_celda_actual = TAMANO_CELDA_BASE
                    cargar_y_escalar_imagenes(tamano_celda_actual) # Volver a cargar imágenes
                
                if nueva_dir:
                    nuevo_estado = enviar_movimiento(nueva_dir)
                    if nuevo_estado:
                        # Detectar si el nivel se ha completado
                        if estado_juego['posicion'] == estado_juego['final']:
                           # El servidor ya ha aumentado el score y creado un nuevo mapa
                           mensaje_estado = f"¡Nivel {estado_juego['score'] + 1} completado!"
                           # El nuevo mapa puede tener otro tamaño, reajustamos la ventana
                           tam_f_nuevo, tam_c_nuevo = nuevo_estado['tamano']
                           ancho_juego = tam_c_nuevo * TAMANO_CELDA_BASE
                           alto_juego = tam_f_nuevo * TAMANO_CELDA_BASE
                           ancho_ventana = ancho_juego
                           alto_ventana = alto_juego + hud_alto + barra_inferior_alto
                           screen = pygame.display.set_mode((ancho_ventana, alto_ventana), pygame.RESIZABLE)
                           tamano_celda_actual = TAMANO_CELDA_BASE # Reiniciamos el tamaño de celda
                           cargar_y_escalar_imagenes(tamano_celda_actual)
                        estado_juego = nuevo_estado
                    camino_solucion = [] # Borra la solución al moverse


        screen.fill(COLOR_FONDO_VENTANA)

        # Dibujar el área del juego (laberinto)
        laberinto_surface = pygame.Surface((ancho_juego, alto_juego))
        laberinto_surface.fill(COLOR_FONDO_VENTANA) # Fondo inicial del laberinto
        dibujar_laberinto(laberinto_surface, estado_juego, tamano_celda_actual)
        if camino_solucion:
            dibujar_solucion(laberinto_surface, camino_solucion, tamano_celda_actual)
        
        screen.blit(laberinto_surface, (0, hud_alto)) # El laberinto empieza después del HUD

        # Dibujar el HUD y la barra inferior
        # Se pasa 'alto_hud' explícitamente y 'alto_juego' como el inicio de la barra inferior
        dibujar_hud(screen, estado_juego, font_hud, font_small, ancho_ventana, hud_alto, alto_juego, mensaje_estado)
        
        pygame.display.flip()
        clock.tick(30)

    pygame.quit()
    sys.exit()

if __name__ == "__main__":
    main()