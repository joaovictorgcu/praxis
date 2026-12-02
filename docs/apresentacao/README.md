# Apresentação técnica — motor de prazos e geração de peças

Material de apresentação das duas funcionalidades descritas em
[`../prazos-e-documentos.md`](../prazos-e-documentos.md). Tudo o que aparece nos slides
(classes, métodos, endpoints, tabelas, respostas e telas) é do projeto real.

| Arquivo | O que é |
|---|---|
| [`praxis-prazos-e-pecas.pdf`](praxis-prazos-e-pecas.pdf) | Os slides, com sumário clicável, links entre slides, links para os arquivos do repositório e marcadores |
| [`praxis-prazos-e-pecas.pptx`](praxis-prazos-e-pecas.pptx) | A fonte editável: formas nativas do PowerPoint (nada é imagem, fora as capturas de tela) e a fala de cada slide nas notas do apresentador |
| [`falas.md`](falas.md) | O roteiro de fala, slide a slide (o mesmo texto das notas) |
| [`roteiro-demo.md`](roteiro-demo.md) | A demonstração ao vivo, passo a passo, com o que fazer se ela falhar |
| [`perguntas.md`](perguntas.md) | Perguntas prováveis, com a resposta curta e o slide que a sustenta |
| [`prints/`](prints) | 17 capturas reais da aplicação, usadas nos slides |
| [`capturas.mjs`](capturas.mjs) | O script que tira as capturas (Chrome headless + DevTools Protocol) |
| [`fonte/`](fonte) | O código que monta o deck |

## Estrutura do deck (54 slides)

| Parte | Slides | Conteúdo |
|---|---:|---|
| Abertura | 2 | capa e sumário |
| 1. Contextualização | 4 | o problema, onde a fatia se encaixa, o que cada funcionalidade entrega, origem dos requisitos |
| 2. Arquitetura do projeto | 10 | camadas, mapa de responsabilidades, DDD, padrões, como estava, como ficou, pacotes, dois exemplos, uma requisição de ponta a ponta |
| 3. Motor de prazos | 12 | modelo, contagem (regra, caso real e código), abrir prazo, ciclo de vida, suspensão/retomada/dilação, varredura, régua, agenda, persistência, erros |
| 4. Geração de peças | 13 | os quatro momentos da peça, Template Method, campos, modelos (Interpreter), diagrama de sequência, origem de cada dado e caso real, resultado, o caso de uso no código, sigilo, versões, persistência, falhas |
| 5. Integração e fluxo de dados | 3 | mapa de integrações e dois fluxos origem → processamento → destino |
| 6. Testes e validação | 6 | níveis de verificação, duas matrizes de rastreabilidade, ponta a ponta, problemas encontrados, limitações |
| 7. Conclusão | 4 | o que foi entregue, ganhos e evolução, roteiro da demonstração, mapa de perguntas |

## Navegação no PDF

- **Sumário** (slide 2): cada bloco leva à parte.
- **Rodapé** de todos os slides: abas "Sumário" e uma por parte.
- **Blocos e botões** "ver …" dentro dos slides: levam ao slide que detalha o assunto
  (por exemplo, do roteiro da demonstração para a captura de cada passo).
- **Chips azuis com nome de arquivo**: abrem o arquivo no repositório
  (`https://github.com/joaovictorgcu/praxis/blob/main/...`). Só funcionam depois que o
  conteúdo estiver publicado na branch `main`; os caminhos existem no repositório local
  (o build confere um a um).
- **Marcadores** (painel lateral do leitor de PDF): dois níveis, parte → slide.

Nada no deck parece clicável sem ser: os links são gravados no PDF e relidos pelo build.

## Como remontar

Precisa de Python 3 com `python-pptx`, `Pillow` e `PyMuPDF`, e do LibreOffice (conversão para PDF).
As fontes são as do Windows (Segoe UI e Consolas).

```powershell
cd docs\apresentacao\fonte
python montar.py --previa     # gera o .pptx, o .pdf, falas.md e as páginas em _previa\
python validar_pdf.py         # confere o PDF pronto
```

Para refazer as capturas: subir a aplicação (`.\mvnw.cmd spring-boot:run`), abrir um Chrome com
`--headless=new --remote-debugging-port=9223` e rodar `node capturas.mjs prints`. O script
espera uma instância recém-subida (os ids das telas vêm da carga de exemplo).

| Arquivo em `fonte/` | Papel |
|---|---|
| `kit.py` | Caixas, setas, tabelas, painéis de código, imagens e links; mede o texto e reduz o corpo até caber |
| `parte0_abertura.py` … `parte7_conclusao.py` | Um arquivo por parte; cada função é um slide |
| `montar.py` | Monta o `.pptx`, converte, grava links e marcadores no PDF e confere tudo |
| `validar_pdf.py` | Conferência independente do PDF pronto |

## Validação do PDF

Feita em 02/12/2026, sobre o arquivo desta pasta.

| Verificação | Como | Resultado |
|---|---|---|
| Uma página por slide | `validar_pdf.py` | 54 páginas, 54 slides |
| Texto que não cabe na caixa | `kit.py` mede cada texto e avisa no build | nenhum aviso |
| Texto fora da página | `validar_pdf.py` (posição de cada trecho) | nenhum |
| Links internos | `montar.py` relê o PDF: cada forma clicável leva ao slide certo | 522 conferidos |
| Links externos | idem; e cada caminho citado existe no repositório local | 63 links, 51 arquivos |
| Rodapé de navegação | `validar_pdf.py` | presente nos 52 slides de conteúdo |
| Marcadores | `validar_pdf.py` | 61, em 2 níveis, cobrindo todas as páginas |
| Fontes | `validar_pdf.py` | todas embutidas |
| Legibilidade, sobreposição e ordem | inspeção visual das 54 páginas renderizadas (`_previa/`) | corrigidos os problemas encontrados (lista abaixo) |

Problemas encontrados na inspeção visual e corrigidos antes desta versão:

- tabela sobrepondo a coluna vizinha (slide "De onde vem cada dado da peça");
- painel de código com a última linha cortada (slide "O resultado");
- rótulo do diagrama de sequência cobrindo a barra de ativação e outro rótulo;
- captura de tela pequena demais para ler (slide "Modelos cadastrados");
- crases aparecendo no texto em negrito (marcação de código dentro de negrito);
- recorte da auditoria sem o cabeçalho da tabela.

Limitações conhecidas do PDF:

- É exportado **sem** marcação de acessibilidade ("tagged PDF"): a árvore de estrutura que o
  LibreOffice gera para este deck sai inconsistente, e leitores a rejeitam. O texto continua
  selecionável e pesquisável.
- Os links para o GitHub dependem de o conteúdo estar na `main` (ver acima).
- As capturas de tela têm texto pequeno quando projetadas; no PDF, ampliam sem perder
  nitidez (2560 px de largura).
