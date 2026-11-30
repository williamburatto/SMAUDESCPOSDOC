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
- **Logística, financiamento, consórcio e rotas de pirólise:** abas de apoio à tomada de decisão.
- Interface em português, inglês e espanhol.

## Estrutura

| Arquivo | Função |
|---|---|
| `app.py` | Interface Streamlit (arquivo principal) |
| `mas_engine_v5.py` | Agentes (produtor, usina, indústria) e motor de simulação SBCE |
| `decarb_module.py` | Inventário, medidas de abatimento, MACC, roteiro e SBCE por indústria |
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
- **Créditos de remoção:** vêm só do carbono estável do biocarvão. A emissão evitada na rede é contabilizada à parte, para a mesma tonelada não ser contada duas vezes.
- **Redução e compensação:** a "Descarbonização (%)" conta só a redução própria. A "Neutralização (%)" soma a compensação.
- **SBCE:** monitoramento e relato acima de 10 mil tCO₂e/ano; conciliação de cotas acima de 25 mil tCO₂e/ano (art. 30). As cotas gratuitas, o preço das cotas e o limite de uso de CRVE são hipóteses até a publicação do Plano Nacional de Alocação.
- **Distâncias:** distância geográfica (haversine) × 1,3 (fator rodoviário).
- **Preços e custos:** os valores de combustíveis, biomassa e equipamentos são indicativos e podem ser editados na interface. Ajuste-os à realidade da planta antes de usar os resultados em decisões.

## Referências principais

- Lei nº 15.042, de 11 de dezembro de 2024 — institui o SBCE.
- MCTI/SIRENE — fatores de emissão de CO₂ do Sistema Interligado Nacional.
- IPCC (2006). *Guidelines for National Greenhouse Gas Inventories*, vol. 2 (Energia).
- Apata (2025) e Guo et al. (2024) — governança de sistemas multienergia e mecanismos de leilão (ver aba de referências do app).

## Autoria

**William Gouvea Buratto** — UDESC / UniSENAI
Contato: william.buratto@sc.senai.br
