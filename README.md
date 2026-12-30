**Português** | [English](README.en.md)

# Final Fantasy VI em português do Brasil para o FF6 HD-2D

Patch IPS para a ROM americana de *Final Fantasy III* (SNES), feito para rodar no [FF6 HD-2D](https://github.com/saieno/FF6-HD2D) como "Fully supported".

[![Assista ao vídeo de demonstração no X](imagens/capa-video.jpg)](https://x.com/thfagundes/status/2138315626368168227)

[Assista ao vídeo de demonstração no X](https://x.com/thfagundes/status/2138315626368168227) (1 minuto, com som)

## Sobre a tradução

Este projeto é uma **adaptação para o português do Brasil (PT-BR) da tradução em português de Portugal (PT-PT) feita por Arashi / GTP**. Não é uma tradução nova: o crédito do trabalho original é de Arashi / GTP. Sobre essa base, a adaptação passou os textos para o português do Brasil e tornou a ROM compatível com o FF6 HD-2D. Ela também desfaz a censura da versão americana e usa os nomes americanos dos personagens.

**Este repositório não contém a ROM nem o FF6 HD-2D.** Você precisa ter os dois.

## Como aplicar

1. Separe a ROM **Final Fantasy III (USA) 1.0, sem cabeçalho**: 3.145.728 bytes, SHA-1 `4f37e4274ac3b2ea1bedb08aa149d8fc5bb676e7`.
2. Faça uma cópia dela.
3. Aplique `FF6 HD-2D (PT-BR).ips` na cópia com o Floating IPS ou o Lunar IPS.
4. Confira o resultado: 4.194.304 bytes, SHA-1 `3ac211f5fbfba364b7a14f5b3568c10bfefc0833`.
5. Abra a ROM gerada no FF6 HD-2D.

O CRC32 continua igual ao da ROM original (`A27F1C7A`) de propósito: é por ele que o programa reconhece o jogo. O passo a passo completo está no arquivo `.nfo`.

**Saves:** para o programa, esta ROM e a americana são o mesmo jogo e usam a mesma pasta. Não carregue em uma versão um save rápido feito na outra.

## O que muda em relação à tradução original

- Nome interno e CRC32 compatíveis com o FF6 HD-2D.
- Correção de dados de mapas, de eventos e do mapa-múndi alterados por engano.
- Correção de defeitos visuais em lojas, na tela de gravação e nos espers.
- Diálogos, menus, itens, magias, golpes e falas de batalha em português do Brasil, com as letras acentuadas que faltavam.
- Primeiro diálogo igual ao do jogo original, sem a tela de crédito que a tradução acrescentava. O crédito está neste README e no `.nfo`.
- Nomes dos personagens iguais aos da versão americana: Terra, Locke, Sabin, Strago, Kefka, Gestahl, Banon, Maduin e Vicks.
- Censura da versão americana desfeita com os gráficos da japonesa: seis desenhos de inimigos e espers, três fundos da batalha final e as placas "PUB" dos bares (menos em Nikeah, onde o HD-2D só reconhece a placa americana). O logotipo não muda.

## O que foi testado

No Windows 11, com o FF6 HD-2D 1.0.0a:

- **Jogo completo**, jogado por thfagundes, sem travamentos até o momento.
- **Teste automático acelerado**, com cada trecho isolado e inimigos de 1 de HP: os 3.084 diálogos, 572 das 576 formações de batalha e 1.548 de 1.697 trechos de eventos e mapas foram concluídos. Os outros 153 passaram do limite de tempo: 152 pararam também na ROM americana, e o restante terminou ao ser repetido com mais tempo.
- **Por amostragem:** lojas, menus, saves, som e trechos da ópera, do colapso do mundo e do final.

Nenhum travamento causado pelo patch foi encontrado.

## Relatar um bug

Use o [formulário de relato](https://github.com/thfagundes/ff6-hd2d-ptbr/issues/new?template=bug_report_pt.md) ([in English](https://github.com/thfagundes/ff6-hd2d-ptbr/issues/new?template=bug_report_en.md)). É preciso ter uma conta no GitHub. Se puder, veja antes se o problema também acontece na ROM americana sem o patch.

## Gerar a ROM pelo código

Requer Python 3, a ROM americana 1.0, a ROM japonesa *Final Fantasy VI* 1.0 (CRC32 `45EF5AC8`) e a ROM com a tradução original de 4 MB (CRC32 `FA8235E3`):

```
python adaptar_rom.py "traduzida.smc" "original.sfc" "japonesa.sfc" "saida.sfc"
```

- `adaptar_rom.py`: compatibilidade com o FF6 HD-2D e correções de dados.
- `revisao_texto.py`: grava as fontes e os textos revisados.
- `restaurar_jp.py`: traz da ROM japonesa os gráficos censurados na americana.
- `textos/`: os textos, em arquivos editáveis.

## Apoie

O patch é gratuito. Se quiser apoiar o trabalho de adaptação, a contribuição é opcional: [buymeacoffee.com/thfagundes](https://buymeacoffee.com/thfagundes).

## Créditos

- Tradução original em PT-PT: Arashi / GTP
- Adaptação para o PT-BR e para o FF6 HD-2D: [thfagundes](https://x.com/thfagundes)
- FF6 HD-2D: [saieno / Saieno Studios](https://github.com/saieno/FF6-HD2D)
- Disassembly usado como referência: [everything8215/ff6](https://github.com/everything8215/ff6)
- Jogo original: Square (hoje Square Enix)

Projeto de fã, gratuito e não oficial, sem vínculo com a Square Enix, a Nintendo ou a Saieno Studios. Não distribua a ROM, original ou modificada.
