"""生成中文目录与侧栏；可选用固定版本的上游目录核查文件清单，不下载、不覆盖译稿。"""
import argparse
import hashlib
import json
from pathlib import Path

DOCS = Path(__file__).resolve().parents[1] / 'docs'
BOOK = DOCS / 'math-for-llms'
REV = '1fd3d13a099df97532bcfcb356535c1cc57afdba'
ORIGINAL = f'https://github.com/RiazML/math-for-llms/blob/{REV}'
# 上游按目录编号排序。若增删、改名或重排，须先核对译名再更新清单指纹。
PATH_HASH = '328daf650b80323df96290f32773d31a5bd41e0414f1f9847695a0ace9faa17c'
LESSONS = {
    '1.1': ('number-systems', '14de2abdd04a6408774281c1727e0628f2630e97f038cea165108dab9da98dd7'),
    '1.2': ('sets-and-logic', '2375d49ad91b12415a983b90903ae7031e746e6731ec26f3660758d98d146002'),
    '1.3': ('functions-and-mappings', '1e9e1809b10067b3d3b5bb004d70b8c093c0916cc5765a034a0e5df0ea6ff30b'),
    '1.4': ('sums-and-products', 'b22bb9dae19cf68193434e04728bf64b03483b2d017a191e6b3f241813809d71'),
    '1.5': ('index-notation', '7bee3c833c718f923c0c2ab2e019fcc58bcac474be987149ab833ed21c475e72'),
    '1.6': ('proof-techniques', '7b6a11a508273f169911225b91d9c15f41000608cf75fa8a97ef67d57147216f'),
    '2.1': ('vectors', '4a07fd1069fa72a2e9a776e93a2eb7547ff5333b0c3e1665e350884bf2d22848'),
    '2.2': ('matrix-operations', '0b653c33fc8abdd13b5042678788ee59f58aa93e883320b9a464548ccbdf458d'),
    '2.3': ('linear-systems', 'c44c197aab9907ef6da5c16162971e44dda1a3f6dc4340c1eda8246fe58a3f85'),
    '2.4': ('determinants', 'a611a3d7f3043f8ee56cbc7ca3bfe25d3572008197b372a884e0da2754ca7ba0'),
    '2.5': ('matrix-rank', 'a9c9e14d124e47df904f0c789f5cbe1c977aa508b4b564f37424681c019f4315'),
    '2.6': ('subspaces', '6dfe7853b54adbb209340f160e23ab0e9db825770ffc739032716f93b992314e'),
    '3.1': ('eigenvalues', 'f1558c9cf59db46fd0294a3060a328a830094c1dcc0e6957e6c115e1edf7a297'),
    '3.2': ('svd', 'b104cd90a6b2b2e833defc2f7ef2d16afd12fb02617edd6c23e6f6d17e41da3a'),
    '3.3': ('pca', '54b6bfa9f7cdf260990e708115d7d0d100bf7a0b73656fe2b953669f51bb1976'),
    '3.4': ('linear-transformations', '1111d18134ad4497daaf1d33928bdeeda5c921b19fabf3f37e569ef49507232f'),
    '3.5': ('orthogonality', '766a121a33e0f5cf0417aa21ee218458678f903d798695ed93791ddf6c767a99'),
    '3.6': ('matrix-norms', 'd4669cd5771689dbbd4c179b2a86761e64514575b9ac39280418f6884468bcd9'),
    '3.7': ('positive-definite', '2dcc4781dbb924143399fbe6e1690f1a2359780eee860f249cd03f85ee98af47'),
    '3.8': ('matrix-decompositions', '46aa0fddedfb98b56802bd6737433f4c1174f568a3c0f9355d947426b49fdb60'),
    '4.1': ('limits-and-continuity', '1f9340d48af16138501c15ac6bbc86061600f32df5767d653df863ed6925d131'),
    '4.2': ('derivatives', '0df47a49d127f567ee74d10ae4782343f4e581a2f07ded9c99c12e811fc592aa'),
    '4.3': ('integration', '44c9298e10c10b58e66c37ed1fb9a6d4bd58e2675c9ef6eb57631236bbea38f1'),
    '4.4': ('series-and-sequences', '4e13d613daa42527401ca9d5d6ac66208d4b52bf926d4f204c7c936bb39163dd'),
    '5.1': ('partial-derivatives', 'be7829c54cac91bdd48a96d84856dc8e7ec575c7b70557545a83373ec80960fa'),
    '5.2': ('jacobian-and-hessian', 'ad64b0deb3a7777cb9ddce408955e72b05b676e002bb7d4c64d9b0c779062fca'),
    '5.3': ('backpropagation', 'd0f75f386915b685c19d662b0bf40fd45af5c1ecf01e7d02e486ebafe01903d0'),
    '5.4': ('optimality-conditions', '90c8d2eccb0d37c2992d6c514398ec419d887d6deade2fc7e513dc1a9fbd7380'),
    '5.5': ('automatic-differentiation', '9fd9bde9f7315b9cb864f2b82c60b8a3716ef74beaaad1e07a186c569f463388'),
    '6.1': ('random-variables', 'd2dbd58e014eceba715ca917a0f3e307eaf4d110feb307989480b8aaeb48f797'),
    '6.2': ('common-distributions', 'b300087822c2747384f88a84a7cfbf9c9dd9b63af6d2965b7410852d89ae4679'),
    '6.3': ('joint-distributions', 'fc3c034f7ada87164b2755cba02d5827aa470377f95ea550c90375d9711d64ba'),
    '6.4': ('expectation-and-moments', '58ce08171031b0e3938a3a2d94c9f2705b239a2896af1e9a82925a8e240c362f'),
    '6.5': ('concentration-inequalities', 'adfa5937ba092291aad56d73ecc91c09d8a48d8578922ea6df7146128a2a8210'),
    '6.6': ('stochastic-processes', '2e0ad87a690bf2be113bef9bad3e84822d8a55d6209ce0d7b6c6977da8f88f35'),
    '6.7': ('markov-chains', '3ea81fc4c09886dfb4a47c3b7dec26143d378cc1bb7d510565c20d640ff73750'),
    '7.1': ('descriptive-statistics', '7526225ead070cff0ef5bf3d2b0e0b576cddd4c32bea9b324a1369b5faec80a8'),
    '7.2': ('estimation-theory', '39d8c28308122f49ee7177943c37a81cf4bdeafa40c0ab65350036355b514595'),
    '7.3': ('hypothesis-testing', '1502006f9868bcf2cc3817fd1e8c87a8c293c638d1988212a35cf6503270fb1a'),
    '7.4': ('bayesian-inference', 'ba946fb1aa5f511692f8f63ef83b1bc8860938e5caaf24e93e2d7b1c74735f42'),
    '7.5': ('time-series', '55d820b21881db6ff4b61da5503bd60e20aaeb3eb239a7827eb02c095a435152'),
    '7.6': ('regression-analysis', '230bc1640313027b7d291f4caaf5fad89e5010f431aa9f7e525058274fff431b'),
    '8.1': ('convex-optimization', '1904a5fa753ef90817bb501e10ee0b6882759a6177420f7b7b09fe3a8d82e685'),
    '8.2': ('gradient-descent', '5bfad9dcd9527737b1b7871ee3fb72654951f35e2cd774cef5671f13c3a64456'),
    '8.3': ('second-order-methods', '112d15dab3ba36d2bfa6496a15d3e576d9940a58702f1470b0289f0652471f6c'),
    '8.4': ('constrained-optimization', 'a927cfdb3231be3a2a44670a823795c472f3f8ba28be6f209be46b9d91620efe'),
    '8.5': ('stochastic-optimization', '8e64d619de691b8a494263cd0cf02cea92b639ec831f36ea0aac587c04363e3c'),
    '8.6': ('optimization-landscape', 'c79cf9d7ef1234354528ee5c85e75651cad81017eb135343e025ac61c27ee6e0'),
    '8.7': ('adaptive-learning-rates', '22a199aeff285e63766c2ab98588c48d2e29a9ff102ac54dc744e8a48c184328'),
    '8.8': ('regularization', '54dc26997ab109eeadf283eb9ddafd9af59734399b1eaa02ca83d401d4faede5'),
    '8.9': ('hyperparameter-optimization', '1a7aeaf2bcf0d66c37bea307789fab3dcea3a4a07d1971d9537111f28cb221b5'),
    '8.10': ('learning-rate-schedules', 'f67021fcee23397fc8c86901bb8c62453d60f3bd13c921c1edfe65e712d5bf9a'),
    '9.1': ('entropy', '1b9703b54c7d90a990962a22fa61b30944ff81faba705b512bb759df25fad664'),
    '9.2': ('kl-divergence', '509ece42e008ce20f499b81af9aacdfcb16dbff7d94ee4fd4c8d64eb772f3a28'),
    '9.3': ('mutual-information', '38384dcac716c7c3e2731d838e27a12ea2744fbb51d3044dc28417267c829bf3'),
    '9.4': ('cross-entropy', '3d9b5dd00f4c21abdf5d7ac091088b9b35e3775f9855bfe167532c4bdcebbb19'),
    '9.5': ('fisher-information', 'c5e41e724f683c8c50cbc7ec2d2f79c20f939cd2e77006621436670fa7fbf72f'),
    '10.1': ('floating-point-arithmetic', '2eaea56da0a378d9fb1039ff368886c484ee6f17ee8684bb3717633b9eecedcd'),
    '10.2': ('numerical-linear-algebra', '8a42cfd8559a430429c9ff5ad5696a96c0b598366001e028e1d673c8203ab209'),
    '10.3': ('numerical-optimization', 'c948eb8845d112c0c5dc55080cc2523dd47c32b4b9162d283d90e316ae6867a9'),
    '10.4': ('interpolation-and-approximation', '73b54916f49c08dc224f71fa671cf7cf40a4fe062463b5118ad743c5cd7e4f35'),
    '10.5': ('numerical-integration', '47d9be984449dd07dda676ef2b4366136970ea8b36de7cdfc16192f8ad00127d'),
    '11.1': ('graph-basics', '77df920070f335f78c85282abdedbcd6be037d9950b0ae08e1b85847320b8561'),
    '11.2': ('graph-representations', 'e58fd8953c8d4f26a89181e2254e87aeca73246607098d8c5cb1f13c20af3f9e'),
    '11.3': ('graph-algorithms', '43e1ac9e9faa4646da89c279830ff25616c9dd6e91be5158c6f3c4942b5fa6ea'),
    '11.4': ('spectral-graph-theory', 'b29f0c758c2e41c9d073d9b5753a19dac75e68cfa25f8e5114a093a2e040e3ce'),
    '11.5': ('graph-neural-networks', '2bb4eef9a95ffa363f69604a101d4e5dfe2045e6d06c4be9b4cd206cb42d79d3'),
    '11.6': ('random-graphs', '60dc5898ac3d637baeb55398d7cc93bbe56c163568ad81f6eb4d997a1ba82c72'),
    '12.1': ('normed-spaces', '90a91181d5ffe5aed67a5071047fbeefc828bb8fdf5c82c165bbb03fff182d2e'),
    '12.2': ('hilbert-spaces', '72fabfe6137a8eda644f1a2021ea9b320177f4dafd16c07e980a1e6bcee8c011'),
    '12.3': ('kernel-methods', '262cf22f40624e4d92d6bdb1e9647b7e232d735a40947c7ad539ef16dbba897c'),
    '13.1': ('loss-functions', '9a6d00d97a6b7624aead94e3218be91d228a808bf8a7d2693500dd08fdbdff56'),
    '13.2': ('activation-functions', '4f9836f99979ab6ba03e576f883c01f7e57372b69ce2b5ac6924b0a4c145b509'),
    '13.3': ('normalization-techniques', 'aafbc9180ea23b704b1dd840a82c45c5355db911563b6d74ac0c5e3a8924037c'),
    '13.4': ('sampling-methods', '531a74b35bb37ea70db2b6deffa91bfc0df352971955433e0666e786b69487d5'),
    '14.1': ('linear-models', '646680d19a767d171f9318da1a25e90a61943d379fc169174f48b1f197dbb794'),
    '14.2': ('neural-networks', 'f6ed67acac59869c653f91437989e5d62584e709e637e0e2d4057b406f134741'),
    '14.3': ('probabilistic-models', 'c84c6bbbd182bb1b83c9af307a833bc377797dce5526ebfaa7768fea3b3e3112'),
    '14.4': ('rnn-and-lstm', 'e04d7a93dd148b5b1b231becc594e90ed7b618f4facd00eacb5418de7e5b55a6'),
    '14.5': ('transformer-architecture', 'f77814c7b929d51a00221cf2e3b67d33fbb08d6e257cb5bd020d92bc2565ad48'),
    '14.6': ('reinforcement-learning', '916f2210601005351af3040c5bfb0ef0b9102c1031a06ea77a5a19c3772dfc2a'),
    '14.7': ('generative-models', '9670b92815c355ca0123fcc1f55da2ded515aa4af4c4ec4af51cfad80bf9092e'),
    '14.8': ('convolutional-networks', '6d7bb45dc6dd14c6f1af453e7b2925a750037aa104081bc2b991b738e0b3febd'),
    '15.1': ('tokenization', 'e23affbae827ee4b71c0f7902fc0490fb7696101a6ca385e6f8d05c55f24c884'),
    '15.2': ('embedding-space', '9e12614f07f97ba3a11b49f50a47dd3922019f9b9513716ec8e58ea291caab1f'),
    '15.3': ('attention', 'c557ceb0d7490228c17a76192dad2e13edf2ce08174c7059355525f605938734'),
    '15.4': ('positional-encoding', '9a4de2c37cc633340dc5fc0f40e6521ac74ea466b79b74bbf65b59184f0d0c9b'),
    '15.5': ('language-model-probability', '998fcaa9e8fd44320d4903a3d63454b9c462df2b6dc673545e116eea44276c2f'),
    '15.6': ('training-at-scale', 'cb2276d3158c7dd81a24c5d4df42f9dee5d012fc73ed4dbb0775531e3d624756'),
    '15.7': ('fine-tuning', '4f474d06f0523d935e06f1a04c5aeb2578841dca2ed76a6deca58751b1cf8a75'),
    '15.8': ('scaling-laws', 'ce03178dad9e2ff7c6778ecfc55c172cc85997748a04356f75f68911bdea126e'),
    '15.9': ('efficient-inference', 'ae6b9487c62429ce8d2d04e3f5907abee6525020071cec0829114f5fb5d91c70'),
    '15.10': ('expert-routing', 'e14dbbb50b9d8bddf4e17c31ecba80710885f4d6659572b6eb5fc0d97229746c'),
    '15.11': ('quantization-and-distillation', 'feecdd4d7f66443359f31194dde912a9215911b1d47cd9493d2d0d1cedc60237'),
    '15.12': ('retrieval-and-rag', '5a503967ca74d73fca9cf117bb81b5599e44ec3a82fd7f476a9e3a5e7e2c43ba'),
    '15.13': ('serving-tradeoffs', '64e82396e7a8b82d0d37b54e631d7c4c74f0243a4e10c3446910197ec3002350'),
    '16.1': ('data-formats', '1dcffc45f78c05983f54c5d715328a8ae07ea664787e758a68ab76f1cfea88e9'),
    '16.2': ('jsonl-generation', '0526ee2107aa735f986e1f5535c1de1a7761be34b28cd5114e5b7e0fa3290b7a'),
    '16.3': ('data-quality', '2cd7fd2c99a6a4f5f8157a0e96e89649caf2a07a600be8646d4e759576a71c17'),
    '16.4': ('dataset-assembly', '6d497c1887bdd52bdadc43495469446206aca83867d64108e9b31511c832a3ba'),
    '16.5': ('contamination-audit', '9f78a5216ae7a086fd8f4b98532f2b610c2d26b2b377b52afdadb1bc21e3ac33'),
    '16.6': ('data-governance', '471200f76c611cfea307b9cd0ddcdb54396c6ceaef05e4db4dad0c6dd5ec047e'),
    '16.7': ('data-mixtures', 'a41341ea7120d5f9737c7f5d45777299a9ef8583b80340d82fbe7b3e47bfd499'),
    '17.1': ('capability-benchmarks', '708a2cfc71bee72497839df77760fbae3d41b2ba3479c96a5a9729bcc3181537'),
    '17.2': ('calibration-and-uncertainty', 'a7e0f797b2060b1179e5d8c01c03d2d498ccbb109510afb86653707d2c5ce233'),
    '17.3': ('robustness-and-distribution-shift', 'dc67eeebc014782ca937a10185cc474ed9b4ed0514d1bef9af68ff109e8ffab1'),
    '17.4': ('error-analysis-and-ablations', '7d48934f54b5add4ae72292788a12dee0638f14691952c6aa69e2e79fd0df119'),
    '17.5': ('online-experimentation-and-ab-testing', 'ae43fb80f96e01443fa92213cc44cd71612d3bcc1cd195fa8c58bcf72e47e27d'),
    '18.1': ('instruction-tuning', '6f370435ca139741d3e93b93c2ddbefb1f67f6058fce4d33cb61c61c186ec0c7'),
    '18.2': ('preference-optimization', 'e72e4fb86917f6fa94b1a73fb6c290bcde7006d15358e6de68d2ff32e7807553'),
    '18.3': ('safety-evaluations', '00c6df2635cafd654b6ef9fd7ec7ee860de93e70f8330709d9d77adac8644200'),
    '18.4': ('policy-and-guardrails', 'df485d0791d531062605f6b40a4314e311865301b9ed788c9d37116fdeeba9fc'),
    '18.5': ('human-review-and-monitoring', 'e0ba754701feed1a3f8d82fa615e40702556362e0b9a14a70023e3acfe865da4'),
    '19.1': ('data-versioning-and-lineage', '89989f152df36b6ee52165b8527f8c0b6094b0a6f4d2f90c1ec1f3a59839aba1'),
    '19.2': ('experiment-tracking-and-reproducibility', 'fb4c03fb5e1d6bd8fed6fb73502348612f3d78d60c500dd4ecca3770bd839356'),
    '19.3': ('feature-stores-and-data-contracts', '49c7b7ae7f3d5a7c6ae1a3f768f6e0a6a3d49d50bd6747da9a5f87561a60e91d'),
    '19.4': ('model-serving-and-inference-optimization', '536f276838e0808cdbd864bf081bce937284e09fb1297c1648927f0909349b8d'),
    '19.5': ('monitoring-drift-and-retraining', '74429f8b4e7b95cf20bacd8565c05fa9ed97f7566b622d8f84d75508ac0804a7'),
    '19.6': ('llm-evaluation-and-observability', 'b9256754a4256a300f6d4888d891e22a5f79de76590c078cb7248d1a23b4d585'),
    '20.1': ('fourier-series', '3d40f9ce74e2bf9b9c6db34383cbc91bfb98bf2c42f6bd28dde2ae74c3a3aae4'),
    '20.2': ('fourier-transform', 'e13a68b96556bc44a069e2c85bbd6c7596f8e4f1d03b0d73ab004a827df44290'),
    '20.3': ('dft-and-fft', 'c7e41ed1e8522ded980006db86f51d74a5feb8a71d34f234c1b0399532e3d685'),
    '20.4': ('convolution-theorem', '38e9f357869cac4479e87a6dfb3e98722bd59b1e2495646bbf320fd06117be47'),
    '20.5': ('wavelets', 'b96d2ea2c07c6e65b84a183fb3fdcd634eb338dc29256641b1cbf04ceb000190'),
    '21.1': ('pac-learning', '6c6c6f3c7364a59c5e551d62925db46659f4523c68302e2541116241c3ebb696'),
    '21.2': ('vc-dimension', '16f653b6fd79e4b41f57970d76480141aa85bc070dc746f959a02d33d7f20e1b'),
    '21.3': ('bias-variance-tradeoff', '39d7eef5ab63f95a4a5a2eabd1c213a1790d1f527e26702d6e920ae438b88dcd'),
    '21.4': ('generalization-bounds', '511a1e0ac023c5ae18187eccd8789eb47c2facbecb366281bc6e6e5f1efe02d5'),
    '21.5': ('rademacher-complexity', 'e5d6ff9eb990c5c25addd3a93f39dabcb96c9ff08cf96444f9288ecb30a7d065'),
    '22.1': ('structural-causal-models', 'e5a68ea6c7f1d2396c0e92286cd2d495321e2c48d19ddafd0ad8d9b874edeb72'),
    '22.2': ('do-calculus', '9cca034d0261031df8606828d216c89b99905b25d9e63c18b389dfe32c11db0f'),
    '22.3': ('counterfactuals', '6f6c805f4a2b40c8c287466a4e90c4affc816c49044768729d1abd8031dfee10'),
    '22.4': ('causal-discovery', '6ff8527bd29a6caa25884d673956eaa47402233f7da65607cd5d0efbe4cfdf5c'),
    '23.1': ('nash-equilibria', 'a2e67b1dbf7b4d1703d9da6beec9edfa5b51d1a8b5028b5376e27cfa6e364193'),
    '23.2': ('minimax-theorem', 'd81be50e7040076091f9b3a3eac601b8316da114adf3fdfa9e03a121a388f9a6'),
    '23.3': ('multi-agent-systems', 'd8e60bcba558ac0f870fe849434b0006b1bd1f2c5a45dd674b8edd933ce5c6b2'),
    '23.4': ('adversarial-game-theory', '05609d0cad7e689c0ef132f12128b29da590237c4d38dfa6d8e717dd87d29e53'),
    '24.1': ('sigma-algebras', '15f39fbca898e3987f96f45e6a948e375dccbcaaf51e467391fc1d47b50d9b7e'),
    '24.2': ('lebesgue-integration', '193b97643c9d755c4884d4d8346419c57f15586ec5abbeaa9ae622443bc2489e'),
    '24.3': ('probability-measure-spaces', '2ffab7ddcea2409e6b95cd319286fe0af66033d2a4617b64e1a855072503553b'),
    '24.4': ('radon-nikodym-theorem', 'a2c01b8d4cda49b233941e75b4e9415bcb02aeafb02f5c2417a4e7c70944b9b0'),
    '25.1': ('manifolds', '18e871f7edd7de7835d9b3771f2354a13ac0e7f3fd4b3f0e63712529ea1fdcb8'),
    '25.2': ('riemannian-geometry', '9410026ddedf61770c922881ab95a86bd675b0fddb92e9d280eb2a8a0ad3cc68'),
    '25.3': ('geodesics', 'a3a24b648a7b6086b5219682dab40780bda17a9918fde6b8a655864be439168f'),
    '25.4': ('optimization-on-manifolds', '144e07121aaab27673260f02422300fff50a63845533cbc0c3efbf3621529586'),
}
PARTS = {
    1: '数学语言与基础', 2: '线性代数与矩阵分析', 4: '微积分与多元微积分',
    6: '概率论与统计学', 8: '优化理论与信息论', 10: '数值计算与数学工具',
    13: '机器学习与深度学习', 15: '大模型原理与工程', 20: '进阶理论与前沿研究',
}
# 每行一个上游专题，首项是专题名，其余是 notes.md 对应的中文节名。
TOPICS = """数学基础|数系与数值表示|集合与逻辑|函数与映射|求和与连乘记号|爱因斯坦求和约定与指标记号|证明方法
线性代数基础|向量与空间|矩阵运算|线性方程组|行列式|矩阵的秩|向量空间与子空间
高等线性代数|特征值与特征向量|奇异值分解|主成分分析|线性变换|正交与标准正交|矩阵范数|正定矩阵|矩阵分解
微积分基础|极限与连续性|导数与微分|积分|级数与数列
多元微积分|偏导数与梯度|雅可比矩阵与海森矩阵|链式法则与反向传播|最优性条件|自动微分
概率论|随机变量入门|常见分布|联合分布|期望与矩|集中不等式|随机过程|马尔可夫链
统计学|描述统计|估计理论|假设检验|贝叶斯推断|时间序列|回归分析
优化方法|凸优化|梯度下降|二阶方法|约束优化|随机优化|优化景观|自适应学习率|正则化方法|超参数优化|学习率调度
信息论|熵|KL 散度|互信息|交叉熵|费舍尔信息
数值方法|浮点运算|数值线性代数|数值优化|插值与逼近|数值积分
图论|图的基本概念|图的表示|图算法|谱图理论|图神经网络|随机图
泛函分析|赋范空间|希尔伯特空间|核方法
机器学习中的数学|损失函数|激活函数|归一化方法|采样方法
模型背后的数学|线性模型|神经网络|概率模型|RNN 与 LSTM|Transformer 架构|强化学习|生成模型|卷积与卷积神经网络
大语言模型中的数学|分词原理|嵌入空间|注意力机制的数学原理|位置编码|语言模型的概率基础|大规模训练|微调原理|规模定律|高效注意力与推理|混合专家与路由|量化与蒸馏|检索与 RAG|推理服务与系统权衡
大模型训练数据流水线|数据格式标准|生成 JSONL|质量检查|数据集组装|污染与去重审计|文档与治理|数据混合比例优化
评估与可靠性|能力基准|校准与不确定性|鲁棒性与分布偏移|误差分析与消融实验|在线实验与 A/B 测试
对齐与安全|指令微调与监督微调|偏好优化、RLHF 与 DPO|红队测试与安全评估|策略与防护机制|人工参与与监控
生产环境的机器学习与 MLOps|数据版本与血缘|实验追踪与可复现性|特征库与数据契约|模型服务与推理优化|监控、漂移与再训练|大模型评估、可观测性与防护
傅里叶分析与信号处理|傅里叶级数|傅里叶变换|离散傅里叶变换与 FFT|卷积定理|小波
统计学习理论|PAC 学习|VC 维|偏差与方差的权衡|泛化界|拉德马赫复杂度
因果推断|结构因果模型|干预演算|反事实|因果发现
博弈论|纳什均衡|极小极大定理|多智能体系统|对抗博弈论
测度论|σ 代数|勒贝格积分|概率测度空间|拉东–尼科迪姆定理
微分几何|流形|黎曼几何|测地线|流形上的优化""".splitlines()


def verify(root, ids):
    paths = sorted(p.relative_to(root).as_posix() for p in root.glob('[0-9]*/*/notes.md'))
    if hashlib.sha256('\n'.join(paths).encode()).hexdigest() != PATH_HASH:
        raise SystemExit('原书目录有变，请核对各节顺序与译名')
    for key, path in zip(ids, paths, strict=True):
        actual = '.'.join(str(int(s[:2])) for s in path.split('/')[:2])
        if actual != key:
            raise SystemExit(f'{key} 和上游的 {path} 顺序不一致')
        for file in ('theory.ipynb', 'exercises.ipynb'):
            if not (root / path).with_name(file).is_file():
                raise SystemExit(f'{path} 缺少 {file}')
        if key in LESSONS:
            slug, digest = LESSONS[key]
            data = (root / path).read_bytes().replace(b'\r\n', b'\n')
            if hashlib.sha256(data).hexdigest() != digest:
                raise SystemExit(f'{key} 原稿已变化，请重新校对')
            if f'{ORIGINAL}/{path}' not in (BOOK / f'{slug}.md').read_text('utf8'):
                raise SystemExit(f'{key} 译稿来源链接不一致')
    if (root / 'LICENSE').read_text('utf8') != (DOCS / 'public/math-for-llms/LICENSE.txt').read_text('utf8'):
        raise SystemExit('上游许可有变化，请复核')


def generate():
    home = '/math-for-llms/'
    sidebar = [{'text': '大模型的数学底座', 'items': [
        {'text': '全书目录与学习路线', 'link': home},
        {'text': '术语、符号与译例', 'link': home + 'glossary'},
        {'text': '智能学习指南', 'link': home + 'ai-learning'},
    ]}]
    ids = []
    lines = []
    for i, row in enumerate(TOPICS, 1):
        if i in PARTS:
            part = list(PARTS).index(i) + 1
            lines.extend([f'## 第{"一二三四五六七八九"[part - 1]}部分 · {PARTS[i]} {{#part-{part}}}', ''])
        title, *sections = row.split('|')
        heading = f'第 {i} 章 · {title}'
        # 原有章节锚点保留在折叠框上，带锚点访问时由 MathMap 展开。
        count = sum(f'{i}.{j}' in LESSONS for j in range(1, len(sections)+1))
        status = f'{count}/{len(sections)} 节可读' if count else f'{len(sections)} 节待译'
        lines.extend([f'<details class="math-chapter" id="chapter-{i}">',
                      f'<summary>{heading} <small>{status}</small></summary>', ''])
        items = []
        for j, name in enumerate(sections, 1):
            key = f'{i}.{j}'
            ids.append(key)
            text = f'{key}　{name}'
            if key in LESSONS:
                slug, _ = LESSONS[key]
                if not (BOOK / f'{slug}.md').is_file():
                    raise SystemExit(f'缺少译稿 {slug}')
                items.append({'text': text, 'link': home + slug})
                lines.append(f'- [{text}](./{slug}.md) · 中文译编 · [{slug}.ipynb](./notebooks/{slug}.md)')
            else:
                items.append({'text': text + '（待译）'})
                lines.append(f'- {text}')
        lines.extend(['', '</details>', ''])
        sidebar.append({'text': heading, 'collapsed': True, 'items': items})
    if len(ids) != 145 or not set(LESSONS).issubset(ids):
        raise SystemExit('请核对全书小节数和译稿编号')
    intro = f'原书共 {len(TOPICS)} 章、{len(ids)} 节。'
    if len(LESSONS) == len(ids):
        intro += '全书中文译编已完成，每节均配有可在线运行的中文 Notebook。'
    else:
        intro += f'当前可读 {len(LESSONS)} 篇中文译编，目录中没有链接的条目均为待译。'
    index = BOOK / 'index.md'
    start, end = '<!-- contents:start -->', '<!-- contents:end -->'
    before, rest = index.read_text('utf8').split(start)
    _, after = rest.split(end)
    return ids, {
        index: before + start + '\n\n' + intro + '\n\n<MathMap />\n\n' + '\n'.join(lines) + '\n' + end + after,
        DOCS / '.vitepress/math-for-llms-sidebar.json': json.dumps(sidebar, ensure_ascii=False, indent=2) + '\n',
    }


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, help=f'上游 {REV} 解压目录')
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    ids, files = generate()
    if args.source:
        verify(args.source, ids)
    for path, content in files.items():
        if args.check:
            if path.read_text('utf8') != content:
                raise SystemExit(f'{path} 已过期')
        else:
            path.write_text(content, encoding='utf8', newline='\n')
    print(f'{len(TOPICS)} 章，{len(ids)} 节，中文译编 {len(LESSONS)} 篇')
