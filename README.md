# QUÍRON 0.1.0 — Laboratório de ensino adaptativo
P25 da primeira leva, programa/motor reutilizável de seleção pedagógica baseada em evidência. Desktop nativo Python/PyQt6, ícone CROMAVÉU original. Esta versão opera **somente com perfis fictícios de laboratório**, sem diagnóstico, sem dados de pessoas reais ou menores, e sem transmissão externa.

![Ícone P25](assets/P25-ICON.png)

## Abrir
Executar ABRIR-QUIRON.bat com Python 3.10+ e PyQt6 instalado. Verificado no Windows Python 3.14 / Qt 6.10.0. Para outro ambiente, instale dependência após revisão de licença; PyQt6 exige análise GPL/comercial para distribuição. Não instala automaticamente.

## Três mesas
1. Objetivo e lacunas: criar perfil LAB sem nome pessoal, confirmar consentimento exclusivamente fictício, escolher política adaptativa ou fixa, selecionar competência e data simulada. Ver pré-requisitos e avaliação inicial.
2. Lição e exercício: item inédito; demonstração ou explicação somente no treino. Corrigir resposta inteira, registrar tentativa e se houve auxílio. Sem revelar resposta antes da avaliação. Dois acertos de treino independentes distintos e último treino correto são condição laboratorial de prontidão, não certificação.
3. Feedback e revisão: métricas separadas de avaliação, treino, retenção e transferência. Revisões 1/3/7/14/30 dias simulados; falha retorna ao treino e intervalo mínimo. Transferência em contexto distinto e sem dica; ausência de prova mantém critério não demonstrado. Comparação fixa/adaptativa usa as mesmas respostas previamente roteirizadas, não evidencia eficácia pedagógica.

## Escopo e limites
Implementadas 3 competências de aritmética (valor posicional, adição e proporções), 4 modalidades de evidência, banco local SQLite transacional, seleção explicável por regras, retenção por datas simuladas, consentimento e revogação, exportação de agregados sem identificador. Não é um avaliador de aptidão, inteligência ou condição clínica; não há usuários reais, tratamento, crianças, adaptação neural, rede, dados sensíveis ou diagnóstico. Não chama MNEMOS, CAIN, METACOG, OTA, RIP ou PROFDIGITAL: contratos futuros separados. Não é homologação de eficácia nem distribuição pública; instalador e licenças não finalizados.

QA: `python -m unittest discover -s tests -p "test_*.py" -v`; `python -c "import runpy;runpy.run_path('tests/smoke_ui.py',run_name='__main__')"`. Provas de três telas desktop Windows com janela não exibida e dados fictícios. A pasta dados/ nasce apenas ao abrir, fora do Git. Código não publicado.

[Arquitetura](documentos/ARQUITETURA.md) · [QA](documentos/HOMOLOGACAO.md) · [Referências](documentos/APRENDIZADO.md)

