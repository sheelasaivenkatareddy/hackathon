# Beetle-tuned cyber security

A working website built around the INCET 2024 paper by R. Lakshman Naik and Sourabh Jain ([DOI](https://doi.org/10.1109/INCET61516.2024.10593255)).

- `public/index.html`: the paper explained, with a live Dung Beetle Optimizer and every published result
- `public/predict.html`: enter connection values and get a prediction
- `public/app.html`: sign-in, live intrusion detection, risk levels, file check and activity log
- `public/model.html`: measured results of this site's own model
- `training/train.py`: trains the model on NSL-KDD (needs `numpy` and `scikit-learn`)

## Run it

    npx serve public

There is no build step and no server. The model runs in the browser, and accounts stay in that browser.

## Retrain

Download NSL-KDD, save the files as `KDDTrain.txt` and `KDDTest.txt`, then:

    python training/train.py <data folder> public
