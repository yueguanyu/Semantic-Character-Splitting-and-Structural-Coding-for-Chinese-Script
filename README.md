# Semantic-Character-Splitting-and-Structural-Coding-for-Chinese-Script
Standard on Semantic Character Splitting and Structural Coding for Chinese Script

This repo builds a Chinese Character Splitting and Structural Coding format; we follow the https://commons.wikimedia.org/wiki/Commons:Chinese_characters_decomposition and The ISO10646 decomposition legend (https://commons.wikimedia.org/wiki/User:Artsakenos/CCD-ISO10646).

原 wikimedia 中的内容在分割结构以及拆分字的组成部分时，基本只进行了一层拆解，但是我们希望将文字拆到基础的原子组件，例如 踩 被分割为 足 采， 但是采依然可以被分割为 爪 木。 这不符合我们的要求，所以我们会将踩分割为 足 爪 木。 而该字的结构也变成了两层 左右结构 和 上下结构，也就是 左 右上 右下。 这样我们需要对每个组成部分的位置进行重新标定。如此形成一套 组件的基础库 以及汉字结构的定位标定方法。

例如： 按照The ISO10646 decomposition legend (https://commons.wikimedia.org/wiki/User:Artsakenos/CCD-ISO10646) 中对汉字结构的分类，分为如下结构，我们需要在此基础上，增加多层次的内容定位标定。
Smbl	Code p.	Name in ISO 10646		Cardinality	Label
吅	2FF0 	IDC LEFT TO RIGHT 		IDC2 		A
吕	2FF1 	IDC ABOVE TO BELOW		IDC2		B
罒	2FF2 	IDC LEFT TO MIDDLE AND RIGHT	IDC3 		K
目	2FF3 	IDC ABOVE TO MIDDLE AND BELOW	IDC3		L
回	2FF4 	IDC FULL SURROUND		IDC2 		I
冂	2FF5 	IDC SURROUND FROM ABOVE		IDC2 		F
凵	2FF6 	IDC SURROUND FROM BELOW		IDC2 		G
匚	2FF7 	IDC SURROUND FROM LEFT		IDC2 		H
厂	2FF8 	IDC SURROUND FROM UPPER LEFT	IDC2 		D
勹	2FF9 	IDC SURROUND FROM UPPER RIGHT	IDC2 		C
匕	2FFA	IDC SURROUND FROM LOWER LEFT	IDC2 		E
.	2FFB	IDC OVERLAID 			IDC2 		J
--- Some more code taken from the one in use at Commons:Chinese_characters_decomposition Chinese Characters Decomposition
一		Graphical primitive, non composition (second character is always *)
咒		Vertical composition, the top part being a repetition.
弼		Horizontal composition of three, the third being the repetition of the first.
品		Repetition of three.
叕		Repetition of four.
冖		Vertical composition, separated by "冖".
?		Unclear, seems compound but ...

["好", "吅", "女", 位置编码, "子", 位置编码, "VND", "/", "女"]
