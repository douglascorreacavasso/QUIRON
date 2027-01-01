# QUÍRON

**Projeto independente — candidato de desenvolvimento (P25). Não instalado, não homologado como produto final.**

## Escopo funcional e arquitetura

Natureza: Laboratório de ensino adaptativo; componente reutilizável.

Design e fluxo: Objetivo de aprendizagem, perfil de lacunas, apresentação de demonstração/explicação/exercício, correção e revisão espaçada; painel resultado por competência e não exposição de dados pessoais.

Arquitetura de código e contratos: quiron/{learner_state,lesson_strategy,exercise,feedback,schedule,assessment,transfer}. Separar métricas de treino e teste; adapta estratégia com provas.

Motores, reuso e integrações: MNEMOS, OTA, RIP Modo Aula, Fábrica de Metacognição, CAIN, PROFDIGITAL.

Etapas/dependências de execução futura: Exercício simples > estratégia comparativa > feedback > transferência em tarefa nova > integração de aula.

Testes e critério de aceite: Validação com dados fictícios, erro corrigido, exercício inédito, retenção e adaptação, privacidade e ausência de afirmação de capacidade sem avaliação.

Vistas propostas: P25-T01 Objetivo e lacunas  |  P25-T02 Lição e exercício  |  P25-T03 Feedback & revisão  |  Índice

## Evidência anterior e limites

Inventário R3 v6, 31/12/2026: 0.1.1: 31 testes; 26 rollback; launcher verificado, 3 telas base

Sintetico pedagogico, sem diagnostico/eficacia/menores/dados reais.

Arquivo ZIP candidato original verificado por SHA256; seleção não destrutiva de texto..

## Publicação e dependências

Esta seleção preserva apenas fontes textuais próprias revisadas, testes e fixtures sintéticas identificadas. Exclui executáveis, imagens, dados privados, capturas, provas locais, backups e fornecedores com aprovação pública pendente. Não equivale ao pacote executável completo; executar apenas em ambiente de desenvolvimento auditado. Nenhuma nova suíte foi executada nesta triagem.

## R02 — agenda consultiva de revisão espaçada
A terceira bancada agora permite consultar a agenda e selecionar uma proposta explicitamente,
sem emitir tarefa nem avançar o relógio do perfil. Tarefas pendentes têm precedência,
seguidas de remediação, revisão elegível vencida e próxima revisão prevista. Uma
competência dependente volta a exigir o primeiro pré-requisito não demonstrado de toda
a cadeia (mesmo quando um intermediário ainda conserva evidência histórica).
A API local `Lab.review_agenda(profile, day)` produz estados e proposta em transação
somente leitura, sem identificadores, respostas ou texto de exercícios; seu recibo SHA-256
verifica integridade do agregado, não certifica validade pedagógica.
A agenda usa exclusivamente perfis e datas simulados, não infere aptidão, diagnóstico,
eficácia ou autorização de transferência externa.

Validação: `python -m unittest discover -s tests -q`. Para testar a interface sem abrir janela:
`python -m tests.smoke_agenda_r02` (ou `PYTHONPATH=. python tests/smoke_agenda_r02.py`).
