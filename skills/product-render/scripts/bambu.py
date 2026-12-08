"""Bambu Lab filament colours, as Bambu Studio lists them (profiles/BBL/filament/filaments_color_codes.json).

Made by reading that file; single-colour filaments only. The values are what Bambu shows on screen for a spool,
not a measurement of printed plastic. Refresh with: render.py filaments --refresh
"""

BAMBU = {
    'ABS': {
        'azure': '#489fdf', 'bambu green': '#00ae42', 'beige': '#dfd1a7', 'black': '#000000', 'blue': '#0a2ca5',
        'lavender': '#7248bd', 'mint': '#7ae1bf', 'navy blue': '#0c2340', 'olive': '#789d4a', 'orange': '#ff6a13',
        'purple': '#af1685', 'red': '#d32941', 'silver': '#87909a', 'tangerine yellow': '#ffc72c',
        'white': '#ffffff', 'yellow': '#fce900',
    },
    'ABS-GF': {
        'black': '#000000', 'blue': '#0c3b95', 'gray': '#c6c6c6', 'green': '#61bf36', 'orange': '#f48438',
        'red': '#e83100', 'white': '#ffffff', 'yellow': '#ffe133',
    },
    'ASA': {
        'black': '#000000', 'blue': '#2140b4', 'gray': '#8a949e', 'green': '#00a6a0', 'red': '#e02928',
        'white': '#fffaf2',
    },
    'ASA Aero': {
        'white': '#f5f1dd',
    },
    'ASA-CF': {
        'black': '#000000',
    },
    'PA6-CF': {
        'black': '#000000',
    },
    'PA6-GF': {
        'black': '#000000', 'blue': '#75aed8', 'brown': '#5b492f', 'gray': '#353533', 'lime': '#c5ed48',
        'orange': '#ff4800', 'white': '#eaeae4', 'yellow': '#ffce00',
    },
    'PAHT-CF': {
        'black': '#000000',
    },
    'PC': {
        'black': '#000000', 'clear black': '#686865', 'transparent': '#000000', 'white': '#ffffff',
    },
    'PC FR': {
        'black': '#000000', 'gray': '#a8a8aa', 'white': '#ffffff',
    },
    'PET-CF': {
        'black': '#000000',
    },
    'PETG Basic': {
        'black': '#000000', 'dark beige': '#dbc8b6', 'dark brown': '#4f2c1d', 'gray': '#7f7e83', 'green': '#009639',
        'misty blue': '#688197', 'navy blue': '#0086d6', 'orange': '#ff671f', 'pine green': '#034638',
        'red': '#d6001c', 'reflex blue': '#001489', 'white': '#ffffff', 'yellow': '#fce300',
    },
    'PETG HF': {
        'black': '#000000', 'blue': '#002e96', 'cream': '#f9dfb9', 'dark gray': '#515151', 'forest green': '#39541a',
        'gray': '#adb1b2', 'green': '#00ae42', 'lake blue': '#1f79e5', 'lime green': '#6ee53c', 'orange': '#f75403',
        'peanut brown': '#875718', 'red': '#bc0900', 'white': '#ffffff', 'yellow': '#ffd00b',
    },
    'PETG Matte': {
        'avocado green': '#bce194', 'baby blue': '#b9d9eb', 'black': '#000000', 'gray': '#7f7e83', 'lime': '#c0df16',
        'pink': '#fabbcb', 'violet': '#a7a4e0', 'white': '#ffffff',
    },
    'PETG Translucent': {
        'clear': '#000000', 'translucent brown': '#c9a381', 'translucent gray': '#8e8e8e',
        'translucent light blue': '#61b0ff', 'translucent olive': '#748c45', 'translucent orange': '#ff911a',
        'translucent pink': '#f9c1bd', 'translucent purple': '#d6abff', 'translucent teal': '#77edd7',
    },
    'PETG-CF': {
        'black': '#000000', 'brick red': '#9f332a', 'indigo blue': '#324585', 'malachite green': '#16b08e',
        'titan gray': '#565656', 'violet purple': '#583061',
    },
    'PLA Aero': {
        'black': '#000000', 'gray': '#cdceca', 'white': '#ffffff',
    },
    'PLA Basic': {
        'bambu green': '#00ae42', 'beige': '#f7e6de', 'black': '#000000', 'blue': '#0a2989', 'blue gray': '#5b6579',
        'bright green': '#becf00', 'bronze': '#847d48', 'brown': '#9d432c', 'cobalt blue': '#0056b8',
        'cocoa brown': '#6f5034', 'cyan': '#0086d6', 'dark gray': '#545454', 'gold': '#e4bd68', 'gray': '#8e9089',
        'hot pink': '#f5547c', 'indigo purple': '#482960', 'jade white': '#ffffff', 'light gray': '#d1d3d5',
        'magenta': '#ec008c', 'maroon red': '#9d2235', 'mistletoe green': '#3f8e43', 'orange': '#ff6a13',
        'pink': '#f55a74', 'pumpkin orange': '#ff9016', 'purple': '#5e43b7', 'red': '#c12e1f', 'silver': '#a6a9aa',
        'sunflower yellow': '#fec600', 'turquoise': '#00b1b7', 'yellow': '#f4ee2a',
    },
    'PLA Dynamic': {
        'uv color changing - white to coral': '#ffffff',
    },
    'PLA Galaxy': {
        'brown': '#684a43', 'green': '#3b665e', 'nebulae': '#424379', 'purple': '#594177',
    },
    'PLA Glow': {
        'glow blue': '#7ac0e9', 'glow green': '#a1ffac', 'glow orange': '#ff9d5b', 'glow pink': '#f17b8f',
        'glow yellow': '#f8ff80',
    },
    'PLA Lite': {
        'black': '#000000', 'blue': '#004ea8', 'cocoa brown': '#745335', 'cyan': '#4dafda', 'dark gray': '#8c8b8c',
        'gray': '#999d9d', 'green': '#00bb31', 'matte beige': '#ecc3b2', 'orange': '#ff671f', 'red': '#c6001a',
        'sunflower yellow': '#ffb549', 'white': '#ffffff', 'yellow': '#efe255',
    },
    'PLA Marble': {
        'red granite': '#ad4e38', 'white marble': '#f7f3f0',
    },
    'PLA Matte': {
        'apple green': '#c2e189', 'ash gray': '#9b9ea0', 'bone white': '#cbc6b8', 'caramel': '#ae835b',
        'charcoal': '#000000', 'dark blue': '#042f56', 'dark brown': '#7d6556', 'dark chocolate': '#4d3324',
        'dark green': '#68724d', 'dark red': '#bb3d43', 'desert tan': '#e8dbb7', 'grass green': '#61c680',
        'ice blue': '#a3d8e1', 'ivory white': '#ffffff', 'latte brown': '#d3b7a7', 'lemon yellow': '#f7d959',
        'lilac purple': '#ae96d4', 'mandarin orange': '#f99963', 'marine blue': '#0078bf', 'nardo gray': '#757575',
        'plum': '#950051', 'sakura pink': '#e8afcf', 'scarlet red': '#de4343', 'sky blue': '#56b7e6',
        'terracotta': '#b15533',
    },
    'PLA Metal': {
        'cobalt blue metallic': '#39699e', 'copper brown metallic': '#aa6443', 'iridium gold metallic': '#b39b84',
        'iron gray metallic': '#43403d', 'oxide green metallic': '#1d7c6a',
    },
    'PLA Pure': {
        'absolute black': '#000000', 'apricot': '#ffb673', 'baby blue': '#a4dbe8', 'milky pink': '#f7ced7',
        'pure white': '#ffffff',
    },
    'PLA Silk': {
        'blue': '#147bd1', 'copper': '#5e4b3c', 'gold': '#e5b03d', 'green': '#4ce4a0', 'pink': '#eeb1c1',
        'purple': '#854ce4', 'silver': '#eaeceb', 'white': '#ffffff',
    },
    'PLA Silk+': {
        'baby blue': '#a8c6ee', 'blue': '#008bda', 'candy green': '#018814', 'candy red': '#d02727',
        'champagne': '#f3cfb2', 'gold': '#f4a925', 'mint': '#96dcb9', 'pink': '#f7ada6', 'purple': '#8671cb',
        'rose gold': '#ba9594', 'silver': '#c8c8c8', 'titan gray': '#5f6367', 'white': '#ffffff',
    },
    'PLA Sparkle': {
        'alpine green sparkle': '#3f5443', 'classic gold sparkle': '#cea629', 'crimson red sparkle': '#792b36',
        'onyx black sparkle': '#2d2b28', 'royal purple sparkle': '#483d8b', 'slate gray sparkle': '#8e9089',
    },
    'PLA Tough': {
        'black': '#25282a', 'gray': '#515a6c', 'lavender blue': '#6667ab', 'light blue': '#0085ad',
        'orange': '#ff7f41', 'pine green': '#00482b', 'silver': '#898d8d', 'vermilion red': '#dd3c22',
        'white': '#f9f7f4', 'yellow': '#fedb00',
    },
    'PLA Tough+': {
        'black': '#000000', 'cyan': '#009bd8', 'gray': '#afb1ae', 'orange': '#dc3a27', 'silver': '#959698',
        'white': '#ffffff', 'yellow': '#f4d53f',
    },
    'PLA Translucent': {
        'blue': '#0047bb', 'cherry pink': '#f5b6cd', 'ice blue': '#b8cde9', 'lavender': '#b8acd6',
        'light jade': '#96d8af', 'mellow yellow': '#f5dbab', 'orange': '#f74e02', 'purple': '#8344b0',
        'red': '#b50011', 'teal': '#009fa1',
    },
    'PLA Wood': {
        'black walnut': '#4f3f24', 'classic birch': '#918669', 'clay brown': '#995f11', 'ochre yellow': '#c98935',
        'rosewood': '#4c241c', 'white oak': '#d6cca3',
    },
    'PLA-CF': {
        'black': '#000000', 'burgundy red': '#951e23', 'iris purple': '#69398e', 'jeans blue': '#6e88bc',
        'lava gray': '#4d5054', 'matcha green': '#5c9748', 'royal blue': '#2842ad',
    },
    'PPA-CF': {
        'black': '#000000',
    },
    'PPS-CF': {
        'black': '#000000',
    },
    'PVA': {
        'clear': '#f0f1a8',
    },
    'Support for ABS': {
        'white': '#ffffff',
    },
    'Support for PA/PET': {
        'green': '#c0df16',
    },
    'Support for PLA': {
        'white': '#ffffff',
    },
    'Support for PLA/PETG': {
        'black': '#000000', 'nature': '#000000',
    },
    'TPU 85A': {
        'black': '#000000', 'light cyan': '#c3e2d6', 'lime green': '#cdea80', 'neon orange': '#f68b1b',
        'rose beige/flesh': '#f3cfb2',
    },
    'TPU 90A': {
        'black': '#000000', 'cocoa brown': '#5c4738', 'crystal blue': '#7eb4e1', 'grape jelly': '#d6abff',
        'quicksilver': '#9ea2a2', 'white': '#ffffff',
    },
    'TPU 95A': {
        'black': '#000000', 'white': '#ffffff',
    },
    'TPU 95A HF': {
        'black': '#101820', 'blue': '#0072ce', 'gray': '#898d8d', 'red': '#c8102e', 'white': '#ffffff',
        'yellow': '#f3e600',
    },
    'TPU for AMS': {
        'black': '#000000', 'blue': '#5898dd', 'gray': '#939393', 'neon green': '#90ff1a', 'red': '#ed0000',
        'white': '#ffffff', 'yellow': '#f9ef41',
    },
}
