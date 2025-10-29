{-# LANGUAGE OverloadedStrings #-}
{-# LANGUAGE DeriveGeneric     #-}

import Web.Scotty
import Data.Aeson
import Data.Aeson.Key (fromText)
import qualified Data.Aeson.KeyMap as KeyMap (lookup)
import Data.Text (unpack)
import Control.Concurrent.STM
import Control.Monad (msum)
import Control.Monad.IO.Class (liftIO)
import System.Random (randomRIO)
import GHC.Generics

-- --- 1. Definición de Tipos ---
-- Volvemos a usar [Int] para que el JSON sea compatible con Python.
-- Esto causará advertencias en la compilación, ¡pero FUNCIONARÁ!
type Pos = [Int]

data GameState = GameState {
    tamano    :: [Int], -- Usamos [Int] para el tamaño también
    inicio    :: Pos,
    final     :: Pos,
    posicion  :: Pos,
    paredes   :: [Pos],
    score     :: Int
} deriving (Show, Generic)

instance ToJSON GameState
instance FromJSON GameState

-- --- 2. Lógica del Juego (Haskell) ---

-- Función principal para generar el mapa (con límite de reintentos)
generarMapa :: Int -> IO GameState
generarMapa nivel = do
    putStrLn $ "--- DEBUG: Intentando generar nivel " ++ show nivel ++ " ---"
    generarMapaConReintento nivel 10

-- Generador auxiliar con límite de 100 intentos
generarMapaConReintento :: Int -> Int -> IO GameState
generarMapaConReintento nivel reintentosRestantes = do
    let tam = 8 + nivel
        tamLista = [tam, tam] -- [Int]
        posInicio = [1, 1]    -- [Int]
    finalF <- randomRIO (2, tam)
    finalC <- randomRIO (2, tam)
    let posFinal = [finalF, finalC] -- [Int]
    let densidad :: Double
        densidad = min (0.2 + (fromIntegral nivel / 40.0)) 0.35
    
    paredesGen <- sequence [ do
        r <- randomRIO (0.0, 1.0)
        let posActual = [f, c] -- [Int]
        if r < densidad && posActual /= posInicio && posActual /= posFinal
            then return (Just posActual)
            else return Nothing
        | f <- [1..tam], c <- [1..tam] ]
        
    let paredesReales = [ p | Just p <- paredesGen ]
    let estadoGenerado = GameState tamLista posInicio posFinal posInicio paredesReales nivel
    
    case resolver estadoGenerado of
        Just _ -> do
            putStrLn "--- DEBUG: ¡Mapa con solución generado!"
            return estadoGenerado
        Nothing -> do
            if reintentosRestantes <= 0
            then do
                putStrLn "--- DEBUG: Límite de reintentos alcanzado."
                return estadoGenerado
            else do
                putStrLn $ "--- DEBUG: Mapa no solucionable, reintentando... (" ++ show (reintentosRestantes - 1) ++ " restantes)"
                generarMapaConReintento nivel (reintentosRestantes - 1)

mover :: String -> GameState -> GameState
mover dir estado =
    let [f, c] = posicion estado 
        [nuevaF, nuevaC] = case dir of
            "n" -> [f - 1, c]
            "s" -> [f + 1, c]
            "o" -> [f, c - 1]
            "e" -> [f, c + 1]
            _   -> [f, c]
            
    in if esValido [nuevaF, nuevaC] estado
       then let nuevoEstado = estado { posicion = [nuevaF, nuevaC] }
            in verificarVictoria nuevoEstado
       else estado

esValido :: Pos -> GameState -> Bool
esValido [f, c] estado =
    let [maxF, maxC] = tamano estado
    in f > 0 && f <= maxF && c > 0 && c <= maxC && not ([f,c] `elem` paredes estado)

verificarVictoria :: GameState -> GameState
verificarVictoria estado =
    if posicion estado == final estado
    then estado { score = score estado + 1 }
    else estado

-- --- 3. Lógica de IA (Haskell) ---
resolver :: GameState -> Maybe [Pos]
resolver estado =
    dfs (final estado) (paredes estado) (tamano estado) [] [posicion estado]

dfs :: Pos -> [Pos] -> [Int] -> [Pos] -> [Pos] -> Maybe [Pos]
dfs meta _ _ visitados (posActual:_) | posActual == meta = Just (reverse visitados)
dfs _ _ _ _ [] = Nothing -- Caso base: cola vacía, no hay solución
dfs meta paredes tam visitados (posActual:cola) =
    let vecinosValidos = [ v | v <- vecinos posActual, esValidoVecino v, v `notElem` visitados ]
        esValidoVecino [f,c] = let [mf,mc] = tam in f>0&&f<=mf&&c>0&&c<=mc&&[f,c]`notElem`paredes
    in msum $ map (\vecino -> dfs meta paredes tam (vecino:visitados) (vecino:cola)) vecinosValidos

vecinos :: Pos -> [Pos]
vecinos [f,c] = [[f-1,c], [f+1,c], [f,c-1], [f,c+1]]

-- --- 4. El Servidor (Main) ---
main :: IO ()
main = do
    estadoInicial <- generarMapa 0
    estadoJuego <- newTVarIO estadoInicial
    
    scotty 8000 $ do
        
        -- Reinicia el juego a Nivel 0 (score 0)
        get "/nuevo" $ do
            liftIO $ putStrLn "--- DEBUG: Petición /nuevo recibida. Reiniciando a Nivel 0."
            nuevoEstado <- liftIO $ generarMapa 0
            liftIO $ atomically $ writeTVar estadoJuego nuevoEstado
            json nuevoEstado
            
        get "/estado" $ do
            estadoActual <- liftIO $ atomically $ readTVar estadoJuego
            json estadoActual
            
        post "/mover" $ do
            jsonBody <- jsonData :: ActionM Object
            case (KeyMap.lookup (fromText "dir") jsonBody) of
                Just (String dirText) -> do
                    let dirString = unpack dirText
                    liftIO $ atomically $ modifyTVar' estadoJuego (mover dirString)
                    
                    estadoModificado <- liftIO $ atomically $ readTVar estadoJuego
                    if posicion estadoModificado == final estadoModificado then do
                        liftIO $ putStrLn $ "--- DEBUG: Nivel " ++ show (score estadoModificado - 1) ++ " completado! Generando Nivel " ++ show (score estadoModificado) ++ " ---"
                        nuevoEstado <- liftIO $ generarMapa (score estadoModificado)
                        liftIO $ atomically $ writeTVar estadoJuego nuevoEstado
                        json nuevoEstado
                    else
                        json estadoModificado
                _ -> json (object ["error" .= ("JSON invalido" :: String)])

        get "/resolver" $ do
            estadoActual <- liftIO $ atomically $ readTVar estadoJuego
            liftIO $ putStrLn "--- DEBUG: Resolviendo laberinto en Haskell..."
            case resolver estadoActual of
                Just camino -> json $ object ["solucion" .= camino]
                Nothing -> json $ object ["solucion" .= ([] :: [Pos])]