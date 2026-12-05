#LIBRERIAS
import streamlit as st
import groq

#VARIABLES
altura_contenedor_chat = 600
stream_status = True

#CONSTANTES
MODELOS = ["openai/gpt-oss-20b", "openai/gpt-oss-120b"]

#FUNCIONES

#ESTA FUNCIÓN UTILIZA STREAMLIT PARA CREAR LA INTERFAZ DE LA PÁGINA Y ADEMÁS RETORNA EL
#MODELO ELEGIDO POR EL USUARIO
def configurar_pagina():

    st.set_page_config(page_title="Chat personal", page_icon= "😎")

    st.title("Mi chat")

    st.sidebar.title("Seleccion de modelos")

    elegirModelo = st.sidebar.selectbox("Elegí un modelo", options=MODELOS, index=0)

    return elegirModelo

#ESTA FUNCION LLAMA A st.secrets PARA OBTENER LA CLAVE DE LA API DE GROQ Y CREA UN USUARIO
#SI LA CLAVE NO ESTÁ CARGADA, MUESTRA UN AVISO EN VEZ DE ROMPER LA PÁGINA
def crear_usuario():
    try:
        clave_secreta = st.secrets["CLAVE_API"]
    except (KeyError, FileNotFoundError):
        st.error("Falta la clave de Groq. Cargala en los Secrets de la app como CLAVE_API.")
        st.stop()
    return groq.Groq(api_key = clave_secreta)

#CONFIGURA EL MODELO DE LENGUAJE PARA QUE PROCESE LA CONVERSACIÓN
#LE MANDAMOS TODO EL HISTORIAL (Y NO SOLO EL ÚLTIMO MENSAJE) PARA QUE SE ACUERDE DE LO QUE HABLAMOS
#AL MODELO SOLO LE PASAMOS "role" Y "content": EL "avatar" ES SOLO PARA MOSTRARLO EN PANTALLA
def configurar_modelo(cliente, modelo_elegido, historial):
    mensajes_para_el_modelo = [{"role" : m["role"], "content" : m["content"]} for m in historial]
    return cliente.chat.completions.create(
        model = modelo_elegido,
        messages = mensajes_para_el_modelo,
        stream = stream_status
    )

#CREAMOS UNA SESION LLAMADA "mensajes" QUE VA A GUARDAR LO QUE LE ESCRIBIMOS AL CHATBOT
def inicializar_estado():
    if "mensajes" not in st.session_state:
        st.session_state.mensajes = []

def actualizar_historial(rol, contenido, avatar):
    st.session_state.mensajes.append({"role" : rol, "content" : contenido, "avatar" : avatar})

def mostrar_historial():
    for mensaje in st.session_state.mensajes:
        with st.chat_message(mensaje["role"], avatar=mensaje["avatar"]):
            st.write(mensaje["content"])

def area_chat():
    contenedor = st.container(height=altura_contenedor_chat, border=True)
    with contenedor:
        mostrar_historial()

#VA DEVOLVIENDO LA RESPUESTA DEL BOT DE A PEDACITOS PARA QUE SE VEA COMO SI ESCRIBIERA
def generar_respuesta(respuesta_completa_del_bot):
    for frase in respuesta_completa_del_bot:
        if frase.choices and frase.choices[0].delta.content:
            yield frase.choices[0].delta.content

#---------------------------IMPLEMENTACION-------------------------------------

def main():
    modelo_elegido_por_el_usuario = configurar_pagina()

    cliente_usuario = crear_usuario()

    inicializar_estado()

    area_chat()

    promt_del_usuario = st.chat_input("Escribí tu prompt: ")

    if promt_del_usuario:
        actualizar_historial("user", promt_del_usuario, "😠")

        try:
            respuesta_del_bot = configurar_modelo(cliente_usuario, modelo_elegido_por_el_usuario, st.session_state.mensajes)

            with st.chat_message("assistant", avatar="😎"):
                respuesta_posta = st.write_stream(generar_respuesta(respuesta_del_bot))

        #SI GROQ DEVUELVE UN ERROR (CLAVE VENCIDA, MODELO APAGADO, LÍMITE DE USO), LO MOSTRAMOS EN PANTALLA
        except groq.APIError as error:
            st.session_state.mensajes.pop()
            st.error(f"Groq devolvió un error: {error}")
            st.stop()

        actualizar_historial("assistant", respuesta_posta, "😎")

        st.rerun()


if __name__ == "__main__":
    main()
