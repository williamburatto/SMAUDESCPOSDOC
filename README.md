# 🌱 Sistema Multiagente para Descarbonização e Geração de Eletricidade em Santa Catarina

Plataforma em Streamlit, desenvolvida no pós-doutorado na UDESC, que simula um **Sistema Multiagente (SMA)** ligando
produtores de resíduos agrícolas, usinas de pirólise e indústrias catarinenses, sob as regras do
**SBCE — Sistema Brasileiro de Comércio de Emissões** (Lei 15.042/2024).

**App publicado:** https://smaudescposdoc.streamlit.app/

## O que a plataforma faz

- **Potencial regional:** resíduos de arroz, soja, milho, trigo e feijão por município (dados do IBGE), com o potencial elétrico e de biocarvão de cada um.
- **Motor multiagente** (`mas_engine_v5.py`):
  - os produtores vendem biomassa às usinas de pirólise mais próximas;
  - as usinas geram eletricidade e biocarvão;
  - as indústrias contratam a eletricidade e compram créditos de remoção, respeitando o saldo de cada usina.
- **Cenários do SBCE:** alocação gratuita, leilão por consignação e leilão tradicional, com os limites legais de 10 mil e 25 mil tCO₂e/ano. Os limites podem ser desativados na barra lateral para o modo ilustrativo.
- **Plano de descarbonização por indústria** (`decarb_module.py`, aba da calculadora):
  - inventário de Escopos 1 e 2 por combustível, frota e processo;
  - medidas de redução com custo (R$/tCO₂e), abatimento e prazo: eficiência térmica, bomba de calor, caldeira a biomassa, syngas e bio-óleo de pirólise, combustível renovável (HVO) na frota e eletricidade renovável;
  - curva de custo marginal de abatimento (MACC) e roteiro de 0 a 36 meses;
  - compensação do residual com créditos de biocarvão, sempre separada da redução própria;
  - enquadramento no SBCE e cenário de custo de cotas.
- **Dados individuais da indústria** (aba da calculadora): modelo setorial ilustrativo, planilha-modelo para download, envio do Excel/CSV com as faturas mensais (anualiza automaticamente) e perfil `.json` para salvar e recarregar a planta. Os dados ficam só na sessão do usuário.
- **Rotas de remoção de carbono** (`carbon_removal.py`, aba 🪨): biocarvão no solo, biocarvão em concreto/asfalto, bio-óleo injetado, BECCS, intemperismo de basalto e mineralização de resíduos, avaliados com os dados da empresa (potencial físico, restrição que limita, custo de referência, permanência, TRL, metodologias) e combinados num plano para cobrir o residual. Remoções são mostradas separadas dos Escopos 1 e 2, como exige o GHG Protocol.
- **dMRV** (`dmrv.py`, aba 📡): registro mensal do que foi realizado (faturas, medidores, CLP, laudos), com o hash SHA-256 de cada evidência e registros encadeados (qualquer alteração é detectada); calcula Escopo 1, Escopo 2 (localização e escolha de compra), redução frente à linha de base ajustada pela produção e remoções por biocarvão; compara com o plano; aponta meses faltantes, valores fora do padrão e registros sem evidência; gera o relatório para o verificador.
- **Financiamento e investidores** (`funding.py`, aba 💼): catálogo de fontes (BNDES Fundo Clima, Finep, Embrapii, Eco Invest, BRDE/BADESC, ESCO, pré-venda de remoções, títulos verdes) com aderência ao projeto, o que falta para acessar cada uma, estrutura de capital sugerida e teaser de uma página para investidores.
- **Mercados regionais** (`market_sim.py`, aba 🌐):
  - a cada ano, um equilíbrio espacial de mercado define quanto resíduo cada município vende a cada polo de usinas, quanto vira eletricidade ou syngas/bio-óleo e para qual cluster industrial ele vai;
  - os preços de equilíbrio (biomassa, combustível renovável, renda de capacidade) saem dos multiplicadores duais;
  - agentes investidores ampliam usinas onde a renda supera o custo do investimento e há biomassa na bacia de captação; agentes industriais ampliam a adoção quando o combustível renovável é competitivo.
- **Portfólio ótimo de medidas** (`portfolio_opt.py`, aba da calculadora): em vez de só ordenar pela curva de custo, um modelo de programação inteira mista escolhe quais medidas implantar, em que escala e em que ano, para reduzir o máximo de emissões dentro do orçamento de cada ano, do prazo-limite e de um teto opcional de OPEX; aceita medidas obrigatórias e excluídas, compara com a escolha pela curva de custo e traça a fronteira orçamento × redução.
- **Pacote de financiamento** (aba da calculadora): fluxo de caixa com financiamento SAC e carência, VPL, TIR, payback, DSCR, plano de MRV por medida, relatório HTML imprimível em PDF e JSON com hash SHA-256.
- **Logística, financiamento, consórcio e rotas de pirólise:** abas de apoio à tomada de decisão.
- Interface em português, inglês e espanhol.

## Estrutura

| Arquivo | Função |
|---|---|
| `app.py` | Interface Streamlit (arquivo principal) |
| `mas_engine_v5.py` | Agentes (produtor, usina, indústria) e motor de simulação SBCE |
| `decarb_module.py` | Inventário, medidas de abatimento, MACC, roteiro e SBCE por indústria |
| `market_sim.py` | Mercados regionais: equilíbrio espacial anual (programa linear) + agentes investidores e industriais |
| `portfolio_opt.py` | Portfólio ótimo de medidas (MILP): escolhe medidas, escala e ano de início dentro do orçamento anual e do prazo |
| `perfil_industria.py` | Perfil individual da indústria: modelos setoriais, planilha-modelo Excel, leitura de Excel/CSV/JSON e exportação do perfil |
| `carbon_removal.py` | Rotas de remoção de carbono de longo prazo: potencial, custo e nota multicritério por empresa |
| `dmrv.py` | dMRV: livro de registros com evidências e cadeia de hashes, importação de faturas e CLP, controle de qualidade, realizado × linha de base × plano, relatório para o verificador |
| `funding.py` | Fontes de financiamento e investidores: aderência ao projeto, o que falta, estrutura de capital e teaser |
| `finance_pack.py` | Pacote de financiamento: fluxo de caixa, VPL, TIR, DSCR, plano de MRV, relatório HTML e JSON com hash |
| `data_sc.py` | Parâmetros das culturas e dados municipais de SC |
| `test_decarb.py` | Testes de consistência do balanço de carbono |
| `app-v40.py` | Versão anterior do app (histórico) |
| `assets/udesc_joinville.png`, `assets/ppgeel_logo.png`, `assets/bandeira_sc.png` | Marcas da UDESC Joinville e do PPGEEL (cabeçalho) e bandeira de Santa Catarina (aba de logística) |
| `BDSCv2.csv`, `analise PD*.png`, `index.html`, mapa `.webp` | Dados municipais, figuras de apoio e página estática |

## Como rodar localmente

```bash
git clone https://github.com/williamburatto/smaudescposdoc.git
cd smaudescposdoc
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
streamlit run app.py
```

Para rodar os testes:

```bash
pip install -r requirements-dev.txt
python -m pytest test_decarb.py
```

## Implantação no Streamlit Cloud

O Streamlit Cloud instala o `requirements.txt` e executa o `app.py` a cada commit na branch principal. Não é preciso configurar mais nada.

## Premissas e convenções de cálculo

- **Fator de emissão da rede:** 0,0385 tCO₂/MWh (média do SIN em 2023, MCTI/SIRENE). Fica em `FATOR_EMISSAO_REDE`, no `decarb_module.py`, e deve ser atualizado a cada nova publicação do MCTI.
- **Combustíveis:** os fatores de emissão são os valores padrão do IPCC 2006 e consideram só o CO₂ fóssil. O CO₂ de biomassa é biogênico e não entra no Escopo 1. O diesel é tratado como B15.
- **Créditos de remoção:** vêm só do carbono do biocarvão que permanece 100 anos: teor de carbono medido (58,92%) × 44/12 × fator de permanência do IPCC de 0,80 (pirólise a 450–600 °C) = 1,73 tCO₂/t de biocarvão. A emissão evitada na rede é contabilizada à parte, para a mesma tonelada não ser contada duas vezes.
- **Redução e compensação:** a "Descarbonização (%)" conta só a redução própria. A "Neutralização (%)" soma a compensação.
- **SBCE:** monitoramento e relato acima de 10 mil tCO₂e/ano; conciliação de cotas acima de 25 mil tCO₂e/ano (art. 30). As cotas gratuitas, o preço das cotas e o limite de uso de CRVE são hipóteses até a publicação do Plano Nacional de Alocação.
- **Distâncias:** distância geográfica (haversine) × 1,3 (fator rodoviário).
- **Preços e custos:** os valores de combustíveis, biomassa e equipamentos são indicativos e podem ser editados na interface. Ajuste-os à realidade da planta antes de usar os resultados em decisões.

## Referências principais

- Lei nº 15.042, de 11 de dezembro de 2024 — institui o SBCE.
- MCTI/SIRENE — fatores de emissão de CO₂ do Sistema Interligado Nacional.
- IPCC (2006). *Guidelines for National Greenhouse Gas Inventories*, vol. 2 (Energia).
- IPCC (2019). *2019 Refinement*, vol. 4, cap. 2, apêndice 4 — fator de permanência do biocarvão (Fperm).
- GHG Protocol (2026). *Land Sector and Removals Standard* — relato separado de remoções.
- IETA (2026). *Biochar Business Brief*; CDR.fyi/OPIS (2026). *Durable CDR pricing survey* — faixas de preço de remoção.
- Apata (2025) e Guo et al. (2024) — governança de sistemas multienergia e mecanismos de leilão (ver aba de referências do app).

## Autoria

**William Gouvea Buratto** — UDESC / UniSENAI
Contato: william.buratto@sc.senai.br
