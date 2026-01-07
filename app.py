import streamlit as st
import zipfile
import requests
import re
import io

st.set_page_config(page_title="Conversor ZPL Master", layout="centered")

st.title("🖨️ Conversor ZPL Universal (Multi-Páginas)")
st.markdown("""
Esta versão corrige o problema de "apenas 1 página". 
Ele envia o arquivo limpo para a API sem limitar o índice de impressão.
""")

# --- Sidebar ---
st.sidebar.header("Configurações")
width = st.sidebar.number_input("Largura (polegadas)", min_value=1.0, value=4.0, step=0.1)
height = st.sidebar.number_input("Altura (polegadas)", min_value=1.0, value=6.0, step=0.1)
dpmm = st.sidebar.selectbox("Densidade", options=[8, 12, 24], index=0, help="8dpmm = 203dpi")

def get_full_labelary_pdf(zpl_code, width, height, dpmm):
    """
    Envia o ZPL completo para a API sem índice (/0/), 
    o que força o Labelary a retornar TODAS as etiquetas geradas.
    """
    density = f"{dpmm}dpmm"
    label_size = f"{width}x{height}"
    
    # CORREÇÃO CRÍTICA: Removemos o "/0/" do final da URL
    # Antes: .../labels/4x6/0/ (Pede só a 1ª página)
    # Agora: .../labels/4x6/   (Pede todas as páginas)
    url = f"http://api.labelary.com/v1/printers/{density}/labels/{label_size}/"
    
    headers = {'Accept': 'application/pdf'}
    
    try:
        # Garante codificação correta
        if isinstance(zpl_code, str):
            data = zpl_code.encode('utf-8')
        else:
            data = zpl_code
            
        response = requests.post(url, data=data, headers=headers)
        
        if response.status_code == 200:
            return response.content
        else:
            st.error(f"Erro da API: {response.text}")
            return None
    except Exception as e:
        st.error(f"Erro de conexão: {e}")
        return None

# --- Upload ---
uploaded_file = st.file_uploader("Envie seu arquivo ZPL (.zip ou .txt)", type=["zip", "txt"])

if uploaded_file:
    zpl_content = ""
    filename = uploaded_file.name

    # 1. Extração do conteúdo
    if filename.endswith('.zip'):
        try:
            with zipfile.ZipFile(uploaded_file) as z:
                # Tenta achar arquivos txt ou zpl
                valid_files = [f for f in z.namelist() if not f.startswith('__MACOSX') and (f.lower().endswith('.txt') or f.lower().endswith('.zpl'))]
                
                if not valid_files:
                    st.error("Nenhum arquivo .txt ou .zpl válido encontrado no ZIP.")
                else:
                    target_file = valid_files[0]
                    with z.open(target_file) as f:
                        zpl_content = f.read().decode('utf-8', errors='ignore')
                    st.info(f"Processando: `{target_file}`")
        except:
            st.error("Erro ao ler o arquivo ZIP.")
    else:
        zpl_content = uploaded_file.getvalue().decode('utf-8', errors='ignore')

    if zpl_content:
        # 2. Limpeza de "lixo" (Crucial para o seu arquivo)
        # Remove tudo que estiver antes do primeiro comando ZPL (^ ou ~)
        match = re.search(r'[\^~]', zpl_content)
        if match:
            # Mantém apenas do primeiro comando em diante
            cleaned_zpl = zpl_content[match.start():]
            
            # Pequeno hack: Às vezes o arquivo tem quebras de linha ruins que quebram o ~DGR
            # Vamos garantir que comandos ~ comecem em nova linha se estiverem colados
            # (Opcional, mas ajuda em arquivos mal formatados)
            
            if st.button("Converter Tudo para PDF"):
                with st.spinner("Enviando para Labelary (Modo Lote)..."):
                    pdf_bytes = get_full_labelary_pdf(cleaned_zpl, width, height, dpmm)
                    
                    if pdf_bytes:
                        st.success("PDF Gerado com Sucesso!")
                        st.download_button(
                            label="📥 Baixar PDF Completo",
                            data=pdf_bytes,
                            file_name="etiquetas_completo.pdf",
                            mime="application/pdf"
                        )
        else:
            st.warning("Não encontrei comandos ZPL válidos (iniciados com ^ ou ~) no arquivo.")
            st.text_area("Início do conteúdo do arquivo:", zpl_content[:200])