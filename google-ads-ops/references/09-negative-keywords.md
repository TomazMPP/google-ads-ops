# 09 — Negative keyword library

Excluding is as vital as including. This file is the starting library plus — more importantly —
**the rules that stop it being applied blindly**.

> **The lists below are candidates, not a config file.** Every term is wrong for some business. A
> law firm negating "gratuito" is protecting its budget; a legal-aid clinic negating it is deleting
> its market. Read each list against the client's actual business, recorded in
> [`04-client-memory.md`](04-client-memory.md#2-business).

---

## How negatives actually match

This trips people up constantly, and getting it wrong either blocks nothing or blocks a market.

| Type | Written | Blocks |
| --- | --- | --- |
| **Negative broad** | `sapato grátis` | Searches containing **all** those words, in any order — but **no close variants, no synonyms, no plurals** |
| **Negative phrase** | `"sapato grátis"` | Searches containing that exact phrase in that order, with words allowed around it |
| **Negative exact** | `[sapato grátis]` | Only that exact search |

**The critical difference from positive keywords: negatives do not match close variants.** A
positive keyword `sapato` will match `sapatos`; the negative `sapato` will **not** block `sapatos`.
Misspellings, plurals and accent variants must each be listed explicitly.

For Brazilian Portuguese that means listing both accented and unaccented forms — `grátis` *and*
`gratis`, `currículo` *and* `curriculo` — because users type both.

Two more things worth knowing before you build a list:

- **Negatives block; they do not redirect.** A negative in campaign A does not send that traffic to
  campaign B. If you want the traffic elsewhere, that is a second, separate change.
- **Account limits exist** on negatives per campaign, shared lists per account, and members per
  list. They are generous but finite, and they change — check the current limits before building a
  five-thousand-term list.

---

## Where to put them

| Placement | Use for | Script |
| --- | --- | --- |
| **Shared negative list** | The universal lists below — job seekers, freebie hunters, information seekers. Anything that should apply to every campaign, forever | `core/mutations/attach_negative_list.py` |
| **Campaign level** | Business-specific exclusions: services not offered, regions not served, product lines discontinued | `core/mutations/add_negative_keywords.py` |
| **Ad group level** | Sculpting traffic between ad groups within a campaign. Use sparingly — it is the main source of accidental self-blocking | `core/mutations/add_negative_keywords.py` |

A list existing is not a list being used. Verify attachment with the
[`campaign_shared_set` query](05-gaql-cookbook.md#shared-negative-keyword-lists-and-what-they-contain).

---

## The three mandatory categories

### 1. Bargain hunters / freebie seekers

**pt-BR**

```
grátis
gratis
gratuito
gratuita
gratuitamente
de graça
sem custo
sem pagar
barato
barata
mais barato
baratinho
promoção
promocao
desconto
cupom
liquidação
pechincha
low cost
faça você mesmo
faca voce mesmo
diy
caseiro
alternativa gratuita
```

**English**

```
free
for free
cheap
cheapest
discount
coupon
promo code
bargain
diy
do it yourself
homemade
no cost
```

> **Caution:** `promoção`, `desconto` and `cupom` are **buying signals for e-commerce**. Negate them
> for services; think twice for retail.

### 2. Information seekers

**pt-BR**

```
o que é
o que e
o que significa
como fazer
como funciona
por que
para que serve
guia
tutorial
passo a passo
pdf
apostila
ebook
e-book
download
baixar
exemplo
exemplos
modelo
modelos
significado
definição
definicao
wikipedia
youtube
video
vídeo
artigo
blog
notícia
noticia
história
historia
```

**English**

```
what is
how to
how does
why is
guide
tutorial
step by step
pdf
ebook
download
example
template
meaning
definition
wikipedia
youtube
```

> **Caution:** `modelo` / `template` is a **product** for anyone selling templates or documents.
> `como funciona` can be genuine pre-purchase research in high-consideration B2B. Check the search
> terms before negating either.

### 3. Job seekers

**pt-BR**

```
vaga
vagas
emprego
empregos
trabalhar
trabalhe conosco
currículo
curriculo
cv
salário
salario
piso salarial
quanto ganha
estágio
estagio
estagiário
estagiario
concurso
edital
clt
pj
freelancer
carreira
```

**English**

```
jobs
job
careers
hiring
salary
resume
cv
internship
apply
vacancy
```

This category is close to universally safe. Add it as a shared list on day one for almost any
account.

---

## Additional universal categories

### Education and training

```
curso
cursos
aula
aulas
faculdade
graduação
graduacao
pós graduação
pos graduacao
mestrado
certificação
certificacao
treinamento
workshop
como se tornar
como ser
profissão
profissao
```

Unless the client sells training. Then this is the entire market.

### Reputation, complaints and legal exposure

```
reclame aqui
reclamação
reclamacao
é confiável
e confiavel
é golpe
e golpe
golpe
fraude
processo contra
denúncia
denuncia
avaliações
avaliacoes
review
opinião
opiniao
```

> **Caution — this one cuts both ways.** "é confiável" is a **late-funnel trust check** for many
> services, and blocking it can remove buyers who were one reassurance away. Negate the
> complaint-and-fraud cluster; leave the trust-check cluster alone unless the search terms prove it
> is waste for this account.

### Second-hand, rental and free alternatives

```
usado
usada
seminovo
semi novo
segunda mão
segunda mao
olx
mercado livre
enjoei
aluguel
alugar
locação
locacao
emprestado
open source
código aberto
codigo aberto
crack
crackeado
pirata
torrent
```

### Marketplaces and platforms (for e-commerce)

```
mercado livre
shopee
amazon
magalu
magazine luiza
americanas
aliexpress
shein
temu
```

Negate when you sell direct and do not want to pay for comparison traffic that ends on a
marketplace. **Do not negate** if you also sell on those marketplaces.

### Do-it-yourself competitors (for services)

```
sozinho
por conta própria
por conta propria
sem advogado
sem contador
sem agência
sem agencia
planilha
excel
notion
template grátis
gratuito online
online grátis
online gratis
calculadora
simulador
```

---

## Vertical starters

Add these on top of the universal lists.

### Legal services

```
oab
exame de ordem
jurisprudência
jurisprudencia
súmula
sumula
código civil
codigo civil
artigo lei
consulta processo
acompanhar processo
defensoria
defensoria pública
defensoria publica
advogado dativo
justiça gratuita
justica gratuita
pro bono
faculdade de direito
```

Plus every **practice area the firm does not take** — this is usually the single largest source of
waste in a legal account, and it is entirely client-specific. Get the list from
[client memory, section 2](04-client-memory.md#2-business).

### Health and clinics

```
sus
posto de saúde
posto de saude
gratuito pelo sus
sintomas
causas
tratamento caseiro
remédio caseiro
remedio caseiro
bula
cid
cid 10
concurso
residência médica
residencia medica
```

### Home services

```
como consertar
conserto caseiro
faça você mesmo
peça
peças
loja de peças
manual
esquema elétrico
esquema eletrico
curso de
salário de
```

Plus **every neighbourhood, city or region outside the service area** — geographic negatives are
usually more effective here than geo targeting alone, because location targeting keys on user
location while the search text keys on intent.

### E-commerce

```
como fazer
receita
diy
usado
segunda mão
aluguel
atacado
revenda
fornecedor
distribuidor
importar da china
```

`atacado` / `revenda` / `fornecedor` are negatives for B2C and the **entire market** for B2B. Check
which one the client is.

### B2B / SaaS

```
grátis
free
open source
alternativa gratuita
código aberto
tutorial
como usar
login
entrar
suporte
cancelar
cancelamento
reclamação
vagas
salário
o que é
```

`login`, `entrar`, `suporte` and `cancelar` are **existing customers** finding your own site through
search. You are paying to reach people you already have. Negate them from acquisition campaigns.

---

## Applying a list — the protocol

Negatives are writes. They go through [the gate](03-write-gate.md), and they get one extra check in
front of it.

1. **Read first.** Run [search terms by cost](05-gaql-cookbook.md#search-terms-by-cost). Do not
   propose a negative for a term the account has never received — you are adding maintenance
   burden for nothing and risking a future block you will not remember making.
2. **Check what already exists.** `search_term_view.status` tells you whether a term is already
   excluded, and the
   [campaign_criterion query](05-gaql-cookbook.md#campaign-level-negatives-already-in-place) shows
   the current negatives. Duplicates are noise; contradictions are bugs.
3. **Apply the layer-3 rule.** A term with cost and no conversions is a **candidate for
   investigation**, not an automatic negative. If the term converts but the leads do not close, that
   requires a **confirmed closing rate from whoever handles the leads** — the conversion count
   rewards whoever clicks, not whoever buys. See
   [`06-guardrails.md`](06-guardrails.md#do-not-cut-a-keyword-based-on-the-intent-you-infer-from-its-text).
4. **Ask whether it separates at the auction at all.** If the term that distinguishes a good lead
   from a bad one does not appear in the search, **the filter belongs in the funnel, not in the
   auction**, and no negative list will fix it. Say so.
5. **Estimate the blast radius before proposing.** For each candidate, report the cost it would have
   blocked over the window **and** whether it would have blocked any converting term. A negative
   that blocks a converting search term is a mistake you will not notice for a month.
6. **Simulate, approve, apply, read back, commit** — the normal nine steps.
7. **Record it.** Negatives added deliberately are prime candidates for the
   [do-not-revert list](04-client-memory.md#8-do-not-revert-list), especially the counter-intuitive
   ones — and they are exactly what
   [auto-apply recommendations will strip out](06-guardrails.md#auto-apply-recommendations--off-and-never-re-enabled)
   if it is ever switched back on.

---

## Maintenance

- Review search terms **weekly** at first, then monthly once the tail stabilises.
- Re-run the shared-list attachment query after creating any new campaign. **New campaigns do not
  inherit shared negative lists automatically** — this is the most common silent regression in a
  well-maintained account.
- When a negative is removed, it goes in History with the reason, the same as any other change.
