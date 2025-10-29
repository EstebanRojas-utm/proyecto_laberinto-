% --- 0. Configuración ---
:- encoding(utf8).
:- use_module(library(http/thread_httpd)).
:- use_module(library(http/http_dispatch)).
:- use_module(library(http/http_json)).
:- use_module(library(http/http_cors)).

% --- 1. Definición de la ÚNICA Ruta ---
% Usamos POST porque Haskell enviará el mapa en el cuerpo (body)
:- http_handler(root(resolver_ia), manejar_resolver_ia, [method(post)]).

% --- 2. Lógica de IA Pura (Stateless) ---
% Esta lógica NO depende de 'dynamic' facts. Recibe el mapa como argumento.

% Helper para convertir [F,C] de JSON a pos(F,C) de Prolog
json_a_pos([F,C], pos(F,C)).

% Verifica si un movimiento es válido DADO un mapa
movimiento_valido(pos(F, C), [MaxF, MaxC], Paredes) :-
    F > 0, F =< MaxF,
    C > 0, C =< MaxC,
    \+ member(pos(F,C), Paredes). % No está en la lista de paredes

% El resolvedor DFS que ahora toma el mapa como argumento
resolver_dfs(Meta, Meta, _, _, _, Visitados, Visitados).
resolver_dfs(Actual, Meta, Tamano, Paredes, Visitados, Solucion) :-
    pos(F, C) = Actual,
    (   % Genera los 4 posibles movimientos
        (NuevaF is F - 1, NuevaPos = pos(NuevaF, C)) % Norte
    ;   (NuevaF is F + 1, NuevaPos = pos(NuevaF, C)) % Sur
    ;   (NuevaC is C + 1, NuevaPos = pos(F, NuevaC)) % Este
    ;   (NuevaC is C - 1, NuevaPos = pos(F, NuevaC)) % Oeste
    ),
    movimiento_valido(NuevaPos, Tamano, Paredes),
    \+ member(NuevaPos, Visitados),
    resolver_dfs(NuevaPos, Meta, Tamano, Paredes, [NuevaPos | Visitados], Solucion).

% Helper para convertir pos(F,C) de vuelta a [F,C] para JSON
pos_a_lista(pos(F,C), [F,C]).

% --- 3. Manejador de la API ---
manejar_resolver_ia(Request) :-
    http_read_json(Request, JSON_In),
    
    % Extraemos todos los datos del JSON enviado por Haskell
    [MaxF, MaxC] = JSON_In.get(tamano),
    Tamano = [MaxF, MaxC],
    
    ParedesJSON = JSON_In.get(paredes),
    maplist(json_a_pos, ParedesJSON, Paredes), % Convertimos [F,C] a pos(F,C)
    
    [IF, IC] = JSON_In.get(inicio),
    Inicio = pos(IF, IC),
    
    [FF, FC] = JSON_In.get(final),
    Final = pos(FF, FC),
    
    % Intentamos resolver
    (   resolver_dfs(Inicio, Final, Tamano, Paredes, [Inicio], SolucionInvertida)
    ->  % Si se pudo
        reverse(SolucionInvertida, Solucion), % Ordenamos el camino
        maplist(pos_a_lista, Solucion, SolucionJSON),
        reply_json(_{solucion: SolucionJSON})
    ;   % Si no se pudo
        reply_json(_{error: 'No se encontro solucion'})
    ).
    
% --- 4. Iniciar Servidor de IA ---
:- set_setting(http:cors, [*]).
:- http_server(http_dispatch, [port(8001)]). % <-- PUERTO 8001
:- writeln('--- Microservicio de IA (Prolog) listo en puerto 8001 ---').