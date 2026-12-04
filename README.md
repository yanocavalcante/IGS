# Interactive Graphic System (IGS)

Sistema Gráfico Interativo estendido, desenvolvido a partir de linguagem **Python**, **PyQt6** e **NumPy** para criar, transformar e visualizar objetos gráficos em uma interface *desktop*.

Para objetos tridimensionais com faces, o sistema oferece sombreamento com base no Modelo de Iluminação de Phong por pixel e usa um *Z-buffer* para tratar a profundidade. A interface permite ajustar as componentes ambiente, difusa e especular da iluminação e alternar entre luz vinculada à câmera ou ao mundo (teto ou *Headlamp*).

![Viewing red teapot and other models with Phong Shading on IGS.](assets/teapot.png)

## Funcionalidades

- Criação de pontos, linhas, *wireframes*, curvas Bézier e B-Spline, objetos 3D e superfícies Bézier e B-Spline.
- Transformações de translação, escala e rotação, além de navegação, zoom e rotação da câmera.
- Projeções paralela e em perspectiva, com ajuste do centro de projeção (COP).
- Recorte de primitivas na *window* e visualização por *wireframe* ou superfícies preenchidas com iluminação Phong.
- Importação de modelos Wavefront `.obj` e de superfícies descritas em `.obj`, com escolha de cor para objetos criados ou carregados.

Os exemplos de modelos para importação estão em [`assets/models/`](assets/models/).

## Estrutura

- `src/`: código-fonte da aplicação.
- `assets/models/`: modelos e superfícies de exemplo em `.obj`.
- `assets/docs/`: materiais de apoio.
- `AIGen.md`: registro do uso de IA generativa no trabalho.

## Execução

*Obs: os passos a seguir consideram a utilização de um sistema operacional baseado em `Linux`.*

Para executar o programa é recomendado o uso de um ambiente virtual para isolar as dependências necessárias para sua execução do resto do sistema do usuário. Para isso, execute o seguinte comando:

```bash
python3 -m venv {venv_name}
```

Sendo `venv_name` o nome do ambiente virtual de sua escolha. Para ativá-lo e desativá-lo, respectivamente:

```bash
source venv/bin/activate

deactivate
```

Com o ambiente virtual criado e ativado, agora é preciso instalar os pacotes e bibliotecas que o programa utiliza para funcionar normalmente. Para isso, execute o seguinte comando:

```bash
pip install -r requirements.txt
```

Por fim, com os pacotes instalados, basta executar o arquivo principal presente na pasta `src/`:

```bash
python3 main.py
```

Alternativamente, o *script* `run.sh` permite a execução de todos esses passos, de maneira automática:

```bash
chmod +x run.sh

./run.sh
```

## Autores

Rita Louro Barbosa e Yano H. de Melo R. Cavalcante.

INE5420 - Computação Gráfica, Prof. Dr. rer.nat. Aldo von Wangenheim.
