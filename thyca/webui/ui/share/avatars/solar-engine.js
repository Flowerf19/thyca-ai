'use strict';

(function (root, module, exports) {

  root.SOLAR_BASE_SVGS = {"sun": "<svg xmlns=\"http://www.w3.org/2000/svg\" viewBox=\"0 0 200 200\" width=\"200\" height=\"200\" class=\"solar-avatar planet-sun\" role=\"img\" aria-label=\"Sun base solar avatar\">\n  <title>Sun Base Avatar</title>\n  <desc>Fixed-color cat-eared Sun SVG avatar with floating open-bottom flame rays and without expression features.</desc>\n  <defs>\n    <clipPath id=\"sun-body-clip\">\n      <path d=\"M 81.94 60.44 C 92.26 57.17, 107.74 57.17, 118.06 60.44 C 121.50 57.43, 124.51 54.94, 127.09 55.45 C 134.40 62.16, 147.30 77.64, 147.30 101.72 C 147.30 125.46, 126.14 144.72, 100.00 144.72 C 73.86 144.72, 52.70 125.46, 52.70 101.72 C 52.70 77.64, 65.60 62.16, 72.91 55.45 C 75.49 54.94, 78.50 57.43, 81.94 60.44 Z\"/>\n    </clipPath>\n    <style>\n      .planet-sun .planet-base {\n        fill: #FDE08D;\n      }\n      .planet-sun .planet-warm-halo {\n        fill: #FBC867;\n      }\n      .planet-sun .planet-shadow {\n        fill: #F7B14A;\n      }\n      .planet-sun .planet-flame-fill {\n        fill: #FBC45F;\n      }\n      .planet-sun .planet-flame-ink {\n        fill: none;\n        stroke: var(--avatar-outer-ink, #231F1D);\n        stroke-width: var(--avatar-detail-stroke-w, 2.0);\n        stroke-linecap: round;\n        stroke-linejoin: round;\n      }\n      .planet-sun .planet-micro {\n        opacity: var(--avatar-micro-opacity, 1);\n      }\n      .planet-sun .planet-outline {\n        fill: none;\n        stroke: var(--avatar-ink, #231F1D);\n        stroke-width: var(--avatar-stroke-w, 3.2);\n        stroke-linecap: round;\n        stroke-linejoin: round;\n      }\n      .planet-sun .planet-tuck {\n        fill: none;\n        stroke: var(--avatar-ink, #231F1D);\n        stroke-width: calc(var(--avatar-stroke-w, 3.2) * 0.72);\n        stroke-linecap: round;\n        stroke-linejoin: round;\n      }\n      .planet-sun .planet-sparkle {\n        fill: none;\n        stroke: var(--avatar-outer-ink, #231F1D);\n        stroke-width: 2.2;\n        stroke-linecap: round;\n        opacity: var(--avatar-sparkle-opacity, 1);\n      }\n    </style>\n  </defs>\n\n  <g id=\"layer-ring-back\">\n    <g class=\"sun-base-aura\">\n      <path class=\"sun-aura-ring\" fill=\"none\" stroke=\"#FFE07D\" stroke-width=\"7.5\" stroke-opacity=\"0.52\" stroke-linecap=\"round\" stroke-linejoin=\"round\" d=\"M 81.94 60.44 C 92.26 57.17, 107.74 57.17, 118.06 60.44 C 121.50 57.43, 124.51 54.94, 127.09 55.45 C 134.40 62.16, 147.30 77.64, 147.30 101.72 C 147.30 125.46, 126.14 144.72, 100.00 144.72 C 73.86 144.72, 52.70 125.46, 52.70 101.72 C 52.70 77.64, 65.60 62.16, 72.91 55.45 C 75.49 54.94, 78.50 57.43, 81.94 60.44 Z\"/>\n    </g>\n    <g class=\"sun-rays-major\">\n      <path class=\"planet-flame-fill\" fill=\"#FBC45F\" stroke=\"none\" d=\"M 94.60 44.00 C 98.39 34.20, 95.07 24.96, 101.17 16.00 C 99.73 24.96, 107.20 34.20, 105.40 44.00 C 102.97 46.00, 97.03 46.00, 94.60 44.00 Z\"/>\n    <path class=\"planet-flame-ink\" fill=\"none\" stroke=\"#231F1D\" stroke-width=\"2.0\" stroke-linecap=\"round\" stroke-linejoin=\"round\" d=\"M 94.60 44.00 C 98.39 34.20, 95.07 24.96, 101.17 16.00 C 99.73 24.96, 107.20 34.20, 105.40 44.00\"/>\n    <path class=\"planet-flame-fill\" fill=\"#FBC45F\" stroke=\"none\" d=\"M 144.20 59.12 C 150.17 52.55, 161.41 53.53, 166.26 46.75 C 163.15 55.75, 154.74 58.39, 150.36 67.00 C 147.40 66.46, 144.01 62.12, 144.20 59.12 Z\"/>\n    <path class=\"planet-flame-ink\" fill=\"none\" stroke=\"#231F1D\" stroke-width=\"2.0\" stroke-linecap=\"round\" stroke-linejoin=\"round\" d=\"M 144.20 59.12 C 150.17 52.55, 161.41 53.53, 166.26 46.75 C 163.15 55.75, 154.74 58.39, 150.36 67.00\"/>\n    <path class=\"planet-flame-fill\" fill=\"#FBC45F\" stroke=\"none\" d=\"M 158.00 94.80 C 167.45 98.54, 176.36 95.14, 185.00 101.17 C 176.36 99.66, 167.45 107.05, 158.00 105.20 C 156.00 102.86, 156.00 97.14, 158.00 94.80 Z\"/>\n    <path class=\"planet-flame-ink\" fill=\"none\" stroke=\"#231F1D\" stroke-width=\"2.0\" stroke-linecap=\"round\" stroke-linejoin=\"round\" d=\"M 158.00 94.80 C 167.45 98.54, 176.36 95.14, 185.00 101.17 C 176.36 99.66, 167.45 107.05, 158.00 105.20\"/>\n    <path class=\"planet-flame-fill\" fill=\"#FBC45F\" stroke=\"none\" d=\"M 143.84 136.77 C 151.34 142.14, 151.97 153.65, 159.52 157.86 C 149.97 155.64, 146.10 147.38, 136.77 143.84 C 136.95 140.84, 140.84 136.95, 143.84 136.77 Z\"/>\n    <path class=\"planet-flame-ink\" fill=\"none\" stroke=\"#231F1D\" stroke-width=\"2.0\" stroke-linecap=\"round\" stroke-linejoin=\"round\" d=\"M 143.84 136.77 C 151.34 142.14, 151.97 153.65, 159.52 157.86 C 149.97 155.64, 146.10 147.38, 136.77 143.84\"/>\n    <path class=\"planet-flame-fill\" fill=\"#FBC45F\" stroke=\"none\" d=\"M 105.20 156.00 C 101.46 165.45, 104.86 174.36, 98.83 183.00 C 100.34 174.36, 92.95 165.45, 94.80 156.00 C 97.14 154.00, 102.86 154.00, 105.20 156.00 Z\"/>\n    <path class=\"planet-flame-ink\" fill=\"none\" stroke=\"#231F1D\" stroke-width=\"2.0\" stroke-linecap=\"round\" stroke-linejoin=\"round\" d=\"M 105.20 156.00 C 101.46 165.45, 104.86 174.36, 98.83 183.00 C 100.34 174.36, 92.95 165.45, 94.80 156.00\"/>\n    <path class=\"planet-flame-fill\" fill=\"#FBC45F\" stroke=\"none\" d=\"M 63.23 143.84 C 57.86 151.34, 46.35 151.97, 42.14 159.52 C 44.36 149.97, 52.62 146.10, 56.16 136.77 C 59.16 136.95, 63.05 140.84, 63.23 143.84 Z\"/>\n    <path class=\"planet-flame-ink\" fill=\"none\" stroke=\"#231F1D\" stroke-width=\"2.0\" stroke-linecap=\"round\" stroke-linejoin=\"round\" d=\"M 63.23 143.84 C 57.86 151.34, 46.35 151.97, 42.14 159.52 C 44.36 149.97, 52.62 146.10, 56.16 136.77\"/>\n    <path class=\"planet-flame-fill\" fill=\"#FBC45F\" stroke=\"none\" d=\"M 42.00 105.20 C 32.55 101.46, 23.64 104.86, 15.00 98.83 C 23.64 100.34, 32.55 92.95, 42.00 94.80 C 44.00 97.14, 44.00 102.86, 42.00 105.20 Z\"/>\n    <path class=\"planet-flame-ink\" fill=\"none\" stroke=\"#231F1D\" stroke-width=\"2.0\" stroke-linecap=\"round\" stroke-linejoin=\"round\" d=\"M 42.00 105.20 C 32.55 101.46, 23.64 104.86, 15.00 98.83 C 23.64 100.34, 32.55 92.95, 42.00 94.80\"/>\n    <path class=\"planet-flame-fill\" fill=\"#FBC45F\" stroke=\"none\" d=\"M 49.64 67.00 C 41.82 62.80, 40.06 51.66, 32.30 48.59 C 41.79 49.43, 46.38 56.96, 55.80 59.12 C 55.99 62.12, 52.60 66.46, 49.64 67.00 Z\"/>\n      <path class=\"planet-flame-ink\" fill=\"none\" stroke=\"#231F1D\" stroke-width=\"2.0\" stroke-linecap=\"round\" stroke-linejoin=\"round\" d=\"M 49.64 67.00 C 41.82 62.80, 40.06 51.66, 32.30 48.59 C 41.79 49.43, 46.38 56.96, 55.80 59.12\"/>\n    </g>\n    <g class=\"planet-micro sun-rays-minor\">\n      <path class=\"planet-flame-fill\" fill=\"#FBC45F\" stroke=\"none\" d=\"M 122.11 47.37 C 126.27 44.33, 126.07 39.46, 131.37 37.42 C 128.60 40.69, 130.98 46.63, 127.86 50.17 C 125.69 51.34, 122.53 49.79, 122.11 47.37 Z\"/>\n      <path class=\"planet-flame-ink\" fill=\"none\" stroke=\"#231F1D\" stroke-width=\"1.8\" stroke-linecap=\"round\" stroke-linejoin=\"round\" d=\"M 122.11 47.37 C 126.27 44.33, 126.07 39.46, 131.37 37.42 C 128.60 40.69, 130.98 46.63, 127.86 50.17\"/>\n      <path class=\"planet-flame-fill\" fill=\"#FBC45F\" stroke=\"none\" d=\"M 153.22 79.34 C 157.24 76.99, 162.87 80.42, 166.34 77.64 C 163.42 82.12, 158.70 81.49, 155.20 85.43 C 152.85 84.68, 151.76 81.33, 153.22 79.34 Z\"/>\n      <path class=\"planet-flame-ink\" fill=\"none\" stroke=\"#231F1D\" stroke-width=\"1.8\" stroke-linecap=\"round\" stroke-linejoin=\"round\" d=\"M 153.22 79.34 C 157.24 76.99, 162.87 80.42, 166.34 77.64 C 163.42 82.12, 158.70 81.49, 155.20 85.43\"/>\n      <path class=\"planet-flame-fill\" fill=\"#FBC45F\" stroke=\"none\" d=\"M 154.05 118.39 C 157.37 122.32, 162.21 121.78, 164.62 126.93 C 161.16 124.39, 155.40 127.18, 151.65 124.32 C 150.34 122.24, 151.65 118.97, 154.05 118.39 Z\"/>\n      <path class=\"planet-flame-ink\" fill=\"none\" stroke=\"#231F1D\" stroke-width=\"1.8\" stroke-linecap=\"round\" stroke-linejoin=\"round\" d=\"M 154.05 118.39 C 157.37 122.32, 162.21 121.78, 164.62 126.93 C 161.16 124.39, 155.40 127.18, 151.65 124.32\"/>\n      <path class=\"planet-flame-fill\" fill=\"#FBC45F\" stroke=\"none\" d=\"M 125.22 151.22 C 127.91 155.02, 124.99 160.92, 128.06 164.14 C 123.34 161.62, 123.55 156.87, 119.33 153.72 C 119.87 151.32, 123.11 149.94, 125.22 151.22 Z\"/>\n      <path class=\"planet-flame-ink\" fill=\"none\" stroke=\"#231F1D\" stroke-width=\"1.8\" stroke-linecap=\"round\" stroke-linejoin=\"round\" d=\"M 125.22 151.22 C 127.91 155.02, 124.99 160.92, 128.06 164.14 C 123.34 161.62, 123.55 156.87, 119.33 153.72\"/>\n      <path class=\"planet-flame-fill\" fill=\"#FBC45F\" stroke=\"none\" d=\"M 80.67 153.72 C 76.68 156.97, 77.13 161.82, 71.94 164.14 C 74.54 160.72, 71.85 154.92, 74.78 151.22 C 76.89 149.94, 80.13 151.32, 80.67 153.72 Z\"/>\n      <path class=\"planet-flame-ink\" fill=\"none\" stroke=\"#231F1D\" stroke-width=\"1.8\" stroke-linecap=\"round\" stroke-linejoin=\"round\" d=\"M 80.67 153.72 C 76.68 156.97, 77.13 161.82, 71.94 164.14 C 74.54 160.72, 71.85 154.92, 74.78 151.22\"/>\n      <path class=\"planet-flame-fill\" fill=\"#FBC45F\" stroke=\"none\" d=\"M 48.35 124.32 C 44.50 126.95, 38.65 123.92, 35.38 126.93 C 37.98 122.26, 42.73 122.56, 45.95 118.39 C 48.35 118.97, 49.66 122.24, 48.35 124.32 Z\"/>\n      <path class=\"planet-flame-ink\" fill=\"none\" stroke=\"#231F1D\" stroke-width=\"1.8\" stroke-linecap=\"round\" stroke-linejoin=\"round\" d=\"M 48.35 124.32 C 44.50 126.95, 38.65 123.92, 35.38 126.93 C 37.98 122.26, 42.73 122.56, 45.95 118.39\"/>\n      <path class=\"planet-flame-fill\" fill=\"#FBC45F\" stroke=\"none\" d=\"M 44.80 85.43 C 41.22 81.74, 36.42 82.61, 33.66 77.64 C 37.29 79.93, 42.84 76.75, 46.78 79.34 C 48.24 81.33, 47.15 84.68, 44.80 85.43 Z\"/>\n      <path class=\"planet-flame-ink\" fill=\"none\" stroke=\"#231F1D\" stroke-width=\"1.8\" stroke-linecap=\"round\" stroke-linejoin=\"round\" d=\"M 44.80 85.43 C 41.22 81.74, 36.42 82.61, 33.66 77.64 C 37.29 79.93, 42.84 76.75, 46.78 79.34\"/>\n      <path class=\"planet-flame-fill\" fill=\"#FBC45F\" stroke=\"none\" d=\"M 72.14 50.17 C 69.25 46.52, 71.86 40.47, 68.63 37.42 C 73.47 39.68, 73.50 44.44, 77.89 47.37 C 77.47 49.79, 74.31 51.34, 72.14 50.17 Z\"/>\n      <path class=\"planet-flame-ink\" fill=\"none\" stroke=\"#231F1D\" stroke-width=\"1.8\" stroke-linecap=\"round\" stroke-linejoin=\"round\" d=\"M 72.14 50.17 C 69.25 46.52, 71.86 40.47, 68.63 37.42 C 73.47 39.68, 73.50 44.44, 77.89 47.37\"/>\n    </g>\n  </g>\n\n  <g id=\"layer-body\">\n    <path class=\"planet-base\" fill=\"#FDE08D\" stroke=\"none\" d=\"M 81.94 60.44 C 92.26 57.17, 107.74 57.17, 118.06 60.44 C 121.50 57.43, 124.51 54.94, 127.09 55.45 C 134.40 62.16, 147.30 77.64, 147.30 101.72 C 147.30 125.46, 126.14 144.72, 100.00 144.72 C 73.86 144.72, 52.70 125.46, 52.70 101.72 C 52.70 77.64, 65.60 62.16, 72.91 55.45 C 75.49 54.94, 78.50 57.43, 81.94 60.44 Z\"/>\n  </g>\n\n  <g id=\"layer-surface\" clip-path=\"url(#sun-body-clip)\">\n    <path class=\"planet-warm-halo\" fill=\"#FBC867\" stroke=\"none\" d=\"M 48 84 C 55 110, 74 128, 100 128 C 126 128, 145 110, 152 84 L 154 152 L 46 152 Z\"/>\n    <path class=\"planet-shadow\" fill=\"#F7B14A\" stroke=\"none\" d=\"M 48 110 C 66 132, 82 136, 100 136 C 118 136, 134 132, 152 110 L 154 152 L 46 152 Z\"/>\n  </g>\n\n  <g id=\"layer-outline\">\n    <path class=\"planet-outline\" fill=\"none\" stroke=\"#231F1D\" stroke-width=\"3.2\" stroke-linecap=\"round\" stroke-linejoin=\"round\" d=\"M 81.94 60.44 C 92.26 57.17, 107.74 57.17, 118.06 60.44 C 121.50 57.43, 124.51 54.94, 127.09 55.45 C 134.40 62.16, 147.30 77.64, 147.30 101.72 C 147.30 125.46, 126.14 144.72, 100.00 144.72 C 73.86 144.72, 52.70 125.46, 52.70 101.72 C 52.70 77.64, 65.60 62.16, 72.91 55.45 C 75.49 54.94, 78.50 57.43, 81.94 60.44 Z\"/>\n    <path class=\"planet-tuck\" fill=\"none\" stroke=\"#231F1D\" stroke-width=\"2.3\" stroke-linecap=\"round\" stroke-linejoin=\"round\" d=\"M 80.39 60.96 L 81.94 60.44\"/>\n    <path class=\"planet-tuck\" fill=\"none\" stroke=\"#231F1D\" stroke-width=\"2.3\" stroke-linecap=\"round\" stroke-linejoin=\"round\" d=\"M 118.06 60.44 L 119.61 60.96\"/>\n  </g>\n\n  <g id=\"layer-ring-front\"></g>\n\n  <g id=\"face-slot\" data-slot=\"expression\" data-center=\"100,98\" data-safe-box=\"72,85,56,24\"></g>\n\n  <g id=\"layer-accents\">\n    <g class=\"planet-sparkle\" stroke=\"#231F1D\" stroke-width=\"2.2\" stroke-linecap=\"round\" fill=\"none\">\n      <path d=\"M 20.3 20.4 L 19.7 31.6\"/>\n      <path d=\"M 15.2 23.6 L 24.8 28.4\"/>\n      <path d=\"M 15.6 28.8 L 24.4 23.2\"/>\n    </g>\n    <g class=\"planet-sparkle\" stroke=\"#231F1D\" stroke-width=\"2.2\" stroke-linecap=\"round\" fill=\"none\">\n      <path d=\"M 179.8 168.8 L 180.3 179.2\"/>\n      <path d=\"M 175.4 171.8 L 184.6 176.2\"/>\n      <path d=\"M 175.8 176.6 L 184.2 171.4\"/>\n    </g>\n  </g>\n</svg>", "mercury": "<svg xmlns=\"http://www.w3.org/2000/svg\" viewBox=\"0 0 200 200\" width=\"200\" height=\"200\" class=\"solar-avatar planet-mercury\" role=\"img\" aria-label=\"Mercury base solar avatar\">\n  <title>Mercury Base Avatar</title>\n  <desc>Fixed-color cat-eared Mercury SVG avatar with warm golden-apricot rocky craters, without expression features.</desc>\n  <defs>\n    <clipPath id=\"mercury-body-clip\">\n      <path d=\"M 79 54 C 91 50.2, 109 50.2, 121 54 C 125 50.5, 128.5 47.6, 131.5 48.2 C 140 56, 155 74, 155 102 C 155 129.6, 130.4 152, 100 152 C 69.6 152, 45 129.6, 45 102 C 45 74, 60 56, 68.5 48.2 C 71.5 47.6, 75 50.5, 79 54 Z\"/>\n    </clipPath>\n    <style>\n      .planet-mercury .planet-base {\n        fill: #FFC570;\n      }\n      .planet-mercury .planet-highlight {\n        fill: #FFE5BA;\n      }\n      .planet-mercury .planet-shadow {\n        fill: #EA9E42;\n      }\n      .planet-mercury .mercury-crater {\n        fill: #DA8D32;\n        stroke: #231F1D;\n        stroke-width: 2.0;\n        stroke-linecap: round;\n        stroke-linejoin: round;\n      }\n      .planet-mercury .mercury-crater-soft {\n        fill: #E79F45;\n        stroke: #231F1D;\n        stroke-width: 1.9;\n        stroke-linecap: round;\n        stroke-linejoin: round;\n      }\n      .planet-mercury .mercury-pebble {\n        fill: #231F1D;\n      }\n      .planet-mercury .planet-micro {\n        opacity: var(--avatar-micro-opacity, 1);\n      }\n      .planet-mercury .planet-outline {\n        fill: none;\n        stroke: var(--avatar-ink, #231F1D);\n        stroke-width: var(--avatar-stroke-w, 3.2);\n        stroke-linecap: round;\n        stroke-linejoin: round;\n      }\n      .planet-mercury .planet-tuck {\n        fill: none;\n        stroke: var(--avatar-ink, #231F1D);\n        stroke-width: calc(var(--avatar-stroke-w, 3.2) * 0.72);\n        stroke-linecap: round;\n        stroke-linejoin: round;\n      }\n      .planet-mercury .planet-sparkle {\n        fill: none;\n        stroke: var(--avatar-outer-ink, #231F1D);\n        stroke-width: 2.2;\n        stroke-linecap: round;\n        opacity: var(--avatar-sparkle-opacity, 1);\n      }\n    </style>\n  </defs>\n\n  <g id=\"layer-ring-back\"></g>\n\n  <g id=\"layer-body\">\n    <path class=\"planet-base\" fill=\"#FFC570\" stroke=\"none\" d=\"M 79 54 C 91 50.2, 109 50.2, 121 54 C 125 50.5, 128.5 47.6, 131.5 48.2 C 140 56, 155 74, 155 102 C 155 129.6, 130.4 152, 100 152 C 69.6 152, 45 129.6, 45 102 C 45 74, 60 56, 68.5 48.2 C 71.5 47.6, 75 50.5, 79 54 Z\"/>\n  </g>\n\n  <g id=\"layer-surface\" clip-path=\"url(#mercury-body-clip)\">\n    <path class=\"planet-highlight\" fill=\"#FFE5BA\" stroke=\"none\" d=\"M 38 42 L 162 42 L 162 62 C 140 69, 108 71, 76 68.5 C 57 67, 46 73, 38 82 Z\"/>\n    <path class=\"planet-shadow\" fill=\"#EA9E42\" stroke=\"none\" d=\"M 38 140 C 62 144, 96 144.5, 130 141 C 144 139.5, 154 137, 162 133.5 L 162 158 L 38 158 Z\"/>\n    <path class=\"mercury-crater\" fill=\"#DA8D32\" stroke=\"#231F1D\" stroke-width=\"2.0\" stroke-linecap=\"round\" stroke-linejoin=\"round\" d=\"M 114.35 60.33 C 114.58 62.49, 111.92 64.55, 108.41 64.91 C 105.07 65.27, 102.18 63.80, 101.96 61.64 C 101.71 59.29, 104.22 57.11, 107.55 56.76 C 111.06 56.39, 114.10 57.99, 114.35 60.33 Z\"/>\n    <path class=\"mercury-crater-soft\" fill=\"#E79F45\" stroke=\"#231F1D\" stroke-width=\"1.9\" stroke-linecap=\"round\" stroke-linejoin=\"round\" d=\"M 144.91 81.58 C 144.22 83.28, 141.91 83.96, 139.75 83.09 C 137.51 82.18, 136.24 80.06, 136.93 78.36 C 137.56 76.80, 139.89 76.27, 142.14 77.18 C 144.30 78.05, 145.54 80.02, 144.91 81.58 Z\"/>\n    <path class=\"mercury-crater-soft\" fill=\"#E79F45\" stroke=\"#231F1D\" stroke-width=\"1.9\" stroke-linecap=\"round\" stroke-linejoin=\"round\" d=\"M 59.46 90.55 C 60.01 92.25, 58.46 94.27, 56.00 95.07 C 53.49 95.89, 51.00 95.17, 50.45 93.48 C 49.88 91.73, 51.46 89.65, 53.97 88.83 C 56.43 88.03, 58.89 88.80, 59.46 90.55 Z\"/>\n    <path class=\"mercury-crater-soft\" fill=\"#E79F45\" stroke=\"#231F1D\" stroke-width=\"1.9\" stroke-linecap=\"round\" stroke-linejoin=\"round\" d=\"M 80.00 120.28 C 80.62 122.44, 78.44 124.97, 75.12 125.92 C 72.07 126.79, 69.08 125.75, 68.46 123.59 C 67.80 121.29, 69.75 118.72, 72.81 117.84 C 76.12 116.89, 79.34 117.98, 80.00 120.28 Z\"/>\n    <path class=\"mercury-crater\" fill=\"#DA8D32\" stroke=\"#231F1D\" stroke-width=\"2.0\" stroke-linecap=\"round\" stroke-linejoin=\"round\" d=\"M 131.60 119.10 C 131.00 121.60, 128.00 123.00, 124.90 122.20 C 121.70 121.40, 119.60 118.70, 120.20 116.20 C 120.80 113.90, 123.90 112.70, 127.10 113.50 C 130.20 114.30, 132.20 116.80, 131.60 119.10 Z\"/>\n    <path class=\"mercury-crater\" fill=\"#DA8D32\" stroke=\"#231F1D\" stroke-width=\"2.0\" stroke-linecap=\"round\" stroke-linejoin=\"round\" d=\"M 124.60 133.20 C 124.95 135.00, 123.00 136.90, 120.30 137.40 C 117.70 137.85, 115.30 136.75, 114.95 134.95 C 114.60 133.10, 116.50 131.20, 119.15 130.75 C 121.80 130.30, 124.25 131.40, 124.60 133.20 Z\"/>\n    <path class=\"mercury-crater-soft\" fill=\"#E79F45\" stroke=\"#231F1D\" stroke-width=\"1.8\" stroke-linecap=\"round\" stroke-linejoin=\"round\" d=\"M 135.60 131.00 C 135.80 132.30, 134.50 133.50, 132.70 133.70 C 130.90 133.90, 129.30 133.00, 129.10 131.70 C 128.90 130.40, 130.20 129.20, 132.00 129.00 C 133.80 128.80, 135.40 129.70, 135.60 131.00 Z\"/>\n    <circle class=\"mercury-pebble planet-micro\" fill=\"#231F1D\" stroke=\"none\" cx=\"83.6\" cy=\"129.4\" r=\"1.7\"/>\n    <circle class=\"mercury-pebble planet-micro\" fill=\"#231F1D\" stroke=\"none\" cx=\"62.0\" cy=\"70.8\" r=\"1.15\"/>\n    <circle class=\"mercury-pebble planet-micro\" fill=\"#231F1D\" stroke=\"none\" cx=\"142.8\" cy=\"96.8\" r=\"1.1\"/>\n  </g>\n\n  <g id=\"layer-outline\">\n    <path class=\"planet-outline\" fill=\"none\" stroke=\"#231F1D\" stroke-width=\"3.2\" stroke-linecap=\"round\" stroke-linejoin=\"round\" d=\"M 79 54 C 91 50.2, 109 50.2, 121 54 C 125 50.5, 128.5 47.6, 131.5 48.2 C 140 56, 155 74, 155 102 C 155 129.6, 130.4 152, 100 152 C 69.6 152, 45 129.6, 45 102 C 45 74, 60 56, 68.5 48.2 C 71.5 47.6, 75 50.5, 79 54 Z\"/>\n    <path class=\"planet-tuck\" fill=\"none\" stroke=\"#231F1D\" stroke-width=\"2.3\" stroke-linecap=\"round\" stroke-linejoin=\"round\" d=\"M 77.2 54.6 L 79 54\"/>\n    <path class=\"planet-tuck\" fill=\"none\" stroke=\"#231F1D\" stroke-width=\"2.3\" stroke-linecap=\"round\" stroke-linejoin=\"round\" d=\"M 121 54 L 122.8 54.6\"/>\n  </g>\n\n  <g id=\"layer-ring-front\"></g>\n\n  <g id=\"face-slot\" data-slot=\"expression\" data-center=\"100,90\" data-safe-box=\"68,76,64,28\"></g>\n\n  <g id=\"layer-accents\">\n    <g class=\"planet-sparkle\" stroke=\"#231F1D\" stroke-width=\"2.2\" stroke-linecap=\"round\" fill=\"none\">\n      <path d=\"M 28.4 127.1 L 27.5 141.0\"/>\n      <path d=\"M 22.1 130.8 L 33.9 137.2\"/>\n      <path d=\"M 22.4 137.4 L 33.6 130.5\"/>\n    </g>\n    <g class=\"planet-sparkle\" stroke=\"#231F1D\" stroke-width=\"2.2\" stroke-linecap=\"round\" fill=\"none\">\n      <path d=\"M 167.7 46.0 L 168.4 58.1\"/>\n      <path d=\"M 162.8 49.2 L 173.2 54.8\"/>\n      <path d=\"M 163.1 55.0 L 172.9 48.9\"/>\n    </g>\n  </g>\n</svg>", "venus": "<svg xmlns=\"http://www.w3.org/2000/svg\" viewBox=\"0 0 200 200\" width=\"200\" height=\"200\" class=\"solar-avatar planet-venus\" role=\"img\" aria-label=\"Venus base solar avatar\">\n  <title>Venus Base Avatar</title>\n  <desc>Themeable cat-eared Venus SVG avatar without expression features.</desc>\n  <defs>\n    <clipPath id=\"venus-body-clip\">\n      <path d=\"M 79 54 C 91 50.2, 109 50.2, 121 54 C 125 50.5, 128.5 47.6, 131.5 48.2 C 140 56, 155 74, 155 102 C 155 129.6, 130.4 152, 100 152 C 69.6 152, 45 129.6, 45 102 C 45 74, 60 56, 68.5 48.2 C 71.5 47.6, 75 50.5, 79 54 Z\"/>\n    </clipPath>\n    <style>\n      .planet-venus .planet-base {\n        fill: #F3DC9B;\n      }\n      .planet-venus .planet-band-gold {\n        fill: #E6C87B;\n      }\n      .planet-venus .planet-band-cream {\n        fill: #F8E9BC;\n      }\n      .planet-venus .planet-shadow {\n        fill: #E2C273;\n      }\n      .planet-venus .planet-outline {\n        fill: none;\n        stroke: var(--avatar-ink, #231F1D);\n        stroke-width: var(--avatar-stroke-w, 3.2);\n        stroke-linecap: round;\n        stroke-linejoin: round;\n      }\n      .planet-venus .planet-tuck {\n        fill: none;\n        stroke: var(--avatar-ink, #231F1D);\n        stroke-width: calc(var(--avatar-stroke-w, 3.2) * 0.72);\n        stroke-linecap: round;\n        stroke-linejoin: round;\n      }\n      .planet-venus .planet-steam {\n        fill: none;\n        stroke: var(--avatar-outer-ink, #231F1D);\n        stroke-width: 2.3;\n        stroke-linecap: round;\n        stroke-linejoin: round;\n      }\n      .planet-venus .planet-micro {\n        opacity: var(--avatar-micro-opacity, 1);\n      }\n      .planet-venus .planet-sparkle {\n        fill: none;\n        stroke: var(--avatar-outer-ink, #231F1D);\n        stroke-width: 2.2;\n        stroke-linecap: round;\n        opacity: var(--avatar-sparkle-opacity, 1);\n      }\n    </style>\n  </defs>\n\n  <g id=\"layer-ring-back\"></g>\n\n  <g id=\"layer-body\">\n    <path class=\"planet-base\" fill=\"#F3DC9B\" stroke=\"none\" d=\"M 79 54 C 91 50.2, 109 50.2, 121 54 C 125 50.5, 128.5 47.6, 131.5 48.2 C 140 56, 155 74, 155 102 C 155 129.6, 130.4 152, 100 152 C 69.6 152, 45 129.6, 45 102 C 45 74, 60 56, 68.5 48.2 C 71.5 47.6, 75 50.5, 79 54 Z\"/>\n  </g>\n\n  <g id=\"layer-surface\" clip-path=\"url(#venus-body-clip)\">\n    <path class=\"planet-band-cream\" fill=\"#F8E9BC\" stroke=\"none\" d=\"M 38 42 L 162 42 L 162 59.5 C 140 61.5, 118 57.5, 96 59.5 C 74 61.5, 56 58.5, 38 60.5 Z\"/>\n    <path class=\"planet-band-gold\" fill=\"#E6C87B\" stroke=\"none\" d=\"M 38 62.5 C 60 64.5, 84 61.0, 106 63.0 C 128 64.8, 146 61.8, 162 63.2 L 162 72.0 C 142 73.6, 120 70.6, 98 72.2 C 76 73.6, 56 71.0, 38 72.5 Z\"/>\n    <path class=\"planet-band-gold\" fill=\"#E6C87B\" stroke=\"none\" d=\"M 38 112.0 C 58 110.4, 82 114.2, 106 112.0 C 128 110.0, 146 113.2, 162 111.5 L 162 123.5 C 142 125.6, 118 122.2, 94 124.2 C 72 126.0, 54 122.8, 38 124.4 Z\"/>\n    <path class=\"planet-band-cream\" fill=\"#F8E9BC\" stroke=\"none\" d=\"M 38 127.0 C 60 125.4, 84 129.0, 108 126.8 C 130 125.0, 148 128.0, 162 126.6 L 162 137.0 C 142 138.8, 118 135.8, 94 137.6 C 72 139.2, 54 136.4, 38 137.8 Z\"/>\n    <path class=\"planet-shadow\" fill=\"#E2C273\" stroke=\"none\" d=\"M 38 140.5 C 62 143.0, 88 139.6, 112 141.8 C 134 143.6, 150 140.4, 162 141.4 L 162 158 L 38 158 Z\"/>\n  </g>\n\n  <g id=\"layer-outline\">\n    <path class=\"planet-outline\" fill=\"none\" stroke=\"#231F1D\" stroke-width=\"3.2\" stroke-linecap=\"round\" stroke-linejoin=\"round\" d=\"M 79 54 C 91 50.2, 109 50.2, 121 54 C 125 50.5, 128.5 47.6, 131.5 48.2 C 140 56, 155 74, 155 102 C 155 129.6, 130.4 152, 100 152 C 69.6 152, 45 129.6, 45 102 C 45 74, 60 56, 68.5 48.2 C 71.5 47.6, 75 50.5, 79 54 Z\"/>\n    <path class=\"planet-tuck\" fill=\"none\" stroke=\"#231F1D\" stroke-width=\"2.3\" stroke-linecap=\"round\" stroke-linejoin=\"round\" d=\"M 77.2 54.6 L 79 54\"/>\n    <path class=\"planet-tuck\" fill=\"none\" stroke=\"#231F1D\" stroke-width=\"2.3\" stroke-linecap=\"round\" stroke-linejoin=\"round\" d=\"M 121 54 L 122.8 54.6\"/>\n  </g>\n\n  <g id=\"layer-ring-front\"></g>\n\n  <g id=\"face-slot\" data-slot=\"expression\" data-center=\"100,90\" data-safe-box=\"68,76,64,28\"></g>\n\n  <g id=\"layer-accents\">\n    <path class=\"planet-steam\" fill=\"none\" stroke=\"#231F1D\" stroke-width=\"2.3\" stroke-linecap=\"round\" stroke-linejoin=\"round\" d=\"M 44.2 61.5 C 42.6 55.2, 47.4 51.0, 46.8 46.2 S 44.4 40.2, 47.8 36.2\"/>\n    <path class=\"planet-steam planet-micro\" fill=\"none\" stroke=\"#231F1D\" stroke-width=\"2.1\" stroke-linecap=\"round\" stroke-linejoin=\"round\" d=\"M 52.8 53.5 C 51.6 49.0, 55.2 46.0, 54.8 42.2 S 53.0 38.2, 55.6 35.6\"/>\n    <path class=\"planet-steam\" fill=\"none\" stroke=\"#231F1D\" stroke-width=\"2.3\" stroke-linecap=\"round\" stroke-linejoin=\"round\" d=\"M 154.6 62.0 C 157.0 55.6, 151.0 50.8, 151.8 45.8 S 155.0 40.0, 151.2 36.0\"/>\n    <path class=\"planet-steam planet-micro\" fill=\"none\" stroke=\"#231F1D\" stroke-width=\"2.1\" stroke-linecap=\"round\" stroke-linejoin=\"round\" d=\"M 145.8 49.0 C 148.4 45.2, 145.0 42.2, 145.6 39.0 S 146.4 36.2, 143.4 34.4\"/>\n    <g class=\"planet-sparkle\" stroke=\"#231F1D\" stroke-width=\"2.2\" stroke-linecap=\"round\" fill=\"none\">\n      <path d=\"M 167.8 140.1 L 168.3 151.9\"/>\n      <path d=\"M 162.8 143.4 L 173.2 148.6\"/>\n      <path d=\"M 163.3 148.9 L 172.7 143.0\"/>\n    </g>\n  </g>\n</svg>", "earth": "<svg xmlns=\"http://www.w3.org/2000/svg\" viewBox=\"0 0 200 200\" width=\"200\" height=\"200\" class=\"solar-avatar planet-earth\" role=\"img\" aria-label=\"Earth base solar avatar\">\n  <title>Earth Base Avatar</title>\n  <desc>Themeable cat-eared Earth SVG avatar without expression features.</desc>\n  <defs>\n    <clipPath id=\"earth-body-clip\">\n      <path d=\"M 79 54 C 91 50.2, 109 50.2, 121 54 C 125 50.5, 128.5 47.6, 131.5 48.2 C 140 56, 155 74, 155 102 C 155 129.6, 130.4 152, 100 152 C 69.6 152, 45 129.6, 45 102 C 45 74, 60 56, 68.5 48.2 C 71.5 47.6, 75 50.5, 79 54 Z\"/>\n    </clipPath>\n    <style>\n      .planet-earth .planet-base {\n        fill: #AED6EA;\n      }\n      .planet-earth .planet-ocean-highlight {\n        fill: #C4E4F3;\n      }\n      .planet-earth .planet-ocean-shadow {\n        fill: #92C3DC;\n      }\n      .planet-earth .planet-continent {\n        fill: #97E2C2;\n        stroke: #2C5956;\n        stroke-width: var(--avatar-detail-stroke-w, 1.8);\n        stroke-linecap: round;\n        stroke-linejoin: round;\n      }\n      .planet-earth .planet-outline {\n        fill: none;\n        stroke: var(--avatar-ink, #231F1D);\n        stroke-width: var(--avatar-stroke-w, 3.2);\n        stroke-linecap: round;\n        stroke-linejoin: round;\n      }\n      .planet-earth .planet-tuck {\n        fill: none;\n        stroke: var(--avatar-ink, #231F1D);\n        stroke-width: calc(var(--avatar-stroke-w, 3.2) * 0.72);\n        stroke-linecap: round;\n        stroke-linejoin: round;\n      }\n      .planet-earth .planet-sparkle {\n        fill: none;\n        stroke: var(--avatar-outer-ink, #231F1D);\n        stroke-width: 2.2;\n        stroke-linecap: round;\n        opacity: var(--avatar-sparkle-opacity, 1);\n      }\n      .planet-earth .earth-companion-moon {\n        opacity: var(--avatar-sparkle-opacity, 1);\n      }\n      .planet-earth .earth-moon-blood-wash {\n        opacity: 0;\n        transition: opacity 0.35s ease;\n      }\n      .planet-earth .earth-moon-face-happy {\n        opacity: var(--avatar-micro-opacity, 1);\n      }\n      .planet-earth .earth-moon-face-blood {\n        opacity: 0;\n      }\n      .planet-earth .earth-moon-face-cozy {\n        opacity: 0;\n      }\n      .planet-earth .earth-moon-face-panic {\n        opacity: 0;\n      }\n    </style>\n  </defs>\n\n  <g id=\"layer-ring-back\"></g>\n\n  <g id=\"layer-body\">\n    <path class=\"planet-base\" fill=\"#AED6EA\" stroke=\"none\" d=\"M 79 54 C 91 50.2, 109 50.2, 121 54 C 125 50.5, 128.5 47.6, 131.5 48.2 C 140 56, 155 74, 155 102 C 155 129.6, 130.4 152, 100 152 C 69.6 152, 45 129.6, 45 102 C 45 74, 60 56, 68.5 48.2 C 71.5 47.6, 75 50.5, 79 54 Z\"/>\n  </g>\n\n  <g id=\"layer-surface\" clip-path=\"url(#earth-body-clip)\">\n    <path class=\"planet-ocean-highlight\" fill=\"#C4E4F3\" stroke=\"none\" d=\"M 102 44 L 162 44 L 162 114 C 148 100, 144 82, 134 68 S 110 56, 102 44 Z\"/>\n    <path class=\"planet-ocean-shadow\" fill=\"#92C3DC\" stroke=\"none\" d=\"M 38 136 C 62 142, 84 139, 106 141 S 144 137, 162 138 L 162 158 L 38 158 Z\"/>\n    <path class=\"planet-continent\" fill=\"#97E2C2\" stroke=\"#2C5956\" stroke-width=\"1.8\" stroke-linecap=\"round\" stroke-linejoin=\"round\" d=\"M 46 66 C 53 67, 60 69, 64 75 S 66 91, 71 98 S 85 108, 94 110 C 99 109, 98 104, 96 100 S 97 94, 101 96 S 107 97, 110 94 S 113 84, 117 77 S 122 68, 116 64 S 106 67, 105 60 S 112 52, 114 44 L 46 44 Z\"/>\n    <path class=\"planet-continent\" fill=\"#97E2C2\" stroke=\"#2C5956\" stroke-width=\"1.8\" stroke-linecap=\"round\" stroke-linejoin=\"round\" d=\"M 122 44 C 122 52, 124 60, 129 65 S 140 69, 145 63 L 145 44 Z\"/>\n    <path class=\"planet-continent\" fill=\"#97E2C2\" stroke=\"#2C5956\" stroke-width=\"1.8\" stroke-linecap=\"round\" stroke-linejoin=\"round\" d=\"M 98 115 C 106 112, 120 113, 129 119 S 137 131, 128 139 S 116 147, 114 156 L 103 156 C 106 146, 106 138, 101 131 S 94 119, 98 115 Z\"/>\n    <path class=\"planet-continent\" fill=\"#97E2C2\" stroke=\"#2C5956\" stroke-width=\"1.8\" stroke-linecap=\"round\" stroke-linejoin=\"round\" d=\"M 160 82 C 151 84, 146 92, 147 100 S 152 110, 160 110 Z\"/>\n  </g>\n\n  <g id=\"layer-outline\">\n    <path class=\"planet-outline\" fill=\"none\" stroke=\"#231F1D\" stroke-width=\"3.2\" stroke-linecap=\"round\" stroke-linejoin=\"round\" d=\"M 79 54 C 91 50.2, 109 50.2, 121 54 C 125 50.5, 128.5 47.6, 131.5 48.2 C 140 56, 155 74, 155 102 C 155 129.6, 130.4 152, 100 152 C 69.6 152, 45 129.6, 45 102 C 45 74, 60 56, 68.5 48.2 C 71.5 47.6, 75 50.5, 79 54 Z\"/>\n    <path class=\"planet-tuck\" fill=\"none\" stroke=\"#231F1D\" stroke-width=\"2.3\" stroke-linecap=\"round\" stroke-linejoin=\"round\" d=\"M 77.2 54.6 L 79 54\"/>\n    <path class=\"planet-tuck\" fill=\"none\" stroke=\"#231F1D\" stroke-width=\"2.3\" stroke-linecap=\"round\" stroke-linejoin=\"round\" d=\"M 121 54 L 122.8 54.6\"/>\n  </g>\n\n  <g id=\"layer-ring-front\">\n    <g class=\"orbit-actor earth-companion-moon permanent-moon\" data-orbit-id=\"moon\" data-orbit-cx=\"100\" data-orbit-cy=\"102\" data-orbit-rx=\"81\" data-orbit-ry=\"35.51\" data-orbit-inclination=\"64\" data-orbit-tilt=\"-12\" data-orbit-ecc=\"0.05\" data-orbit-speed=\"0.42\" data-orbit-phase=\"2.7227\" data-orbit-base-x=\"0\" data-orbit-base-y=\"0\" data-orbit-depth-scale=\"0.14\" transform=\"translate(26.914, 130.924) scale(1.052)\">\n      <path class=\"earth-moon-base\" fill=\"#F5F2EA\" stroke=\"none\" d=\"M -5.4 -12.6 C -2.2 -13.6, 2.2 -13.6, 5.4 -12.6 L 8.8 -15.0 L 9.8 -10.0 A 14.0 14.0 0 1 1 -9.8 -10.0 L -8.8 -15.0 L -5.4 -12.6 Z\"/>\n      <path class=\"earth-moon-shade\" fill=\"#DDDAD0\" stroke=\"none\" d=\"M 10.2 -7.7 A 13.4 13.4 0 0 1 -9.1 9.5 A 15.4 15.4 0 0 0 10.2 -7.7 Z\"/>\n      <path class=\"earth-moon-blood-wash\" fill=\"#C84632\" fill-opacity=\"0.62\" stroke=\"none\" d=\"M -5.4 -12.6 C -2.2 -13.6, 2.2 -13.6, 5.4 -12.6 L 8.8 -15.0 L 9.8 -10.0 A 14.0 14.0 0 1 1 -9.8 -10.0 L -8.8 -15.0 L -5.4 -12.6 Z\"/>\n      <circle class=\"earth-moon-crater\" cx=\"-7.8\" cy=\"-4.6\" r=\"2.3\" fill=\"#DFDED7\" stroke=\"#6E6D68\" stroke-width=\"1.15\"/>\n      <circle class=\"earth-moon-crater\" cx=\"7.4\" cy=\"5.4\" r=\"2.1\" fill=\"#DFDED7\" stroke=\"#6E6D68\" stroke-width=\"1.1\"/>\n      <circle class=\"earth-moon-pebble\" cx=\"-5.6\" cy=\"7.8\" r=\"1.15\" fill=\"#6E6D68\" stroke=\"none\"/>\n      <circle class=\"earth-moon-pebble\" cx=\"7.2\" cy=\"-5.2\" r=\"0.95\" fill=\"#6E6D68\" stroke=\"none\"/>\n      <g class=\"earth-moon-face earth-moon-face-happy\">\n        <ellipse cx=\"-6.6\" cy=\"2.0\" rx=\"1.7\" ry=\"1.0\" fill=\"#F28B7D\" fill-opacity=\"0.52\" stroke=\"none\"/>\n        <ellipse cx=\"6.6\" cy=\"2.0\" rx=\"1.7\" ry=\"1.0\" fill=\"#F28B7D\" fill-opacity=\"0.52\" stroke=\"none\"/>\n        <circle cx=\"-4.3\" cy=\"-0.6\" r=\"1.5\" fill=\"#231F1D\" stroke=\"none\"/>\n        <circle cx=\"-4.8\" cy=\"-1.2\" r=\"0.5\" fill=\"#FFFDF8\" stroke=\"none\"/>\n        <circle cx=\"4.3\" cy=\"-0.6\" r=\"1.5\" fill=\"#231F1D\" stroke=\"none\"/>\n        <circle cx=\"3.8\" cy=\"-1.2\" r=\"0.5\" fill=\"#FFFDF8\" stroke=\"none\"/>\n        <path fill=\"none\" stroke=\"#231F1D\" stroke-width=\"1.55\" stroke-linecap=\"round\" stroke-linejoin=\"round\" d=\"M -2.8 1.6 Q -1.4 3.4, 0 1.9 Q 1.4 3.4, 2.8 1.6\"/>\n      </g>\n      <g class=\"earth-moon-face earth-moon-face-blood\">\n        <ellipse cx=\"-4.6\" cy=\"-1.0\" rx=\"3.4\" ry=\"2.2\" fill=\"#1E2532\" stroke=\"#231F1D\" stroke-width=\"1.2\"/>\n        <ellipse cx=\"4.6\" cy=\"-1.0\" rx=\"3.4\" ry=\"2.2\" fill=\"#1E2532\" stroke=\"#231F1D\" stroke-width=\"1.2\"/>\n        <path fill=\"none\" stroke=\"#FFFDF8\" stroke-width=\"1.0\" stroke-linecap=\"round\" d=\"M -6.1 -1.9 L -5.0 -0.2 M 3.1 -1.9 L 4.2 -0.2\"/>\n        <path fill=\"none\" stroke=\"#231F1D\" stroke-width=\"1.5\" stroke-linecap=\"round\" d=\"M -1.4 -1.3 L 1.4 -1.3\"/>\n        <path fill=\"none\" stroke=\"#231F1D\" stroke-width=\"1.5\" stroke-linecap=\"round\" d=\"M -2.2 3.8 Q 0.8 4.8, 3.4 2.8\"/>\n      </g>\n      <g class=\"earth-moon-face earth-moon-face-cozy\">\n        <ellipse cx=\"-6.6\" cy=\"2.2\" rx=\"1.7\" ry=\"1.0\" fill=\"#F28B7D\" fill-opacity=\"0.52\" stroke=\"none\"/>\n        <ellipse cx=\"6.6\" cy=\"2.2\" rx=\"1.7\" ry=\"1.0\" fill=\"#F28B7D\" fill-opacity=\"0.52\" stroke=\"none\"/>\n        <path fill=\"none\" stroke=\"#231F1D\" stroke-width=\"1.55\" stroke-linecap=\"round\" d=\"M -6.4 -0.6 Q -4.2 1.8, -2.0 -0.6\"/>\n        <path fill=\"none\" stroke=\"#231F1D\" stroke-width=\"1.55\" stroke-linecap=\"round\" d=\"M 2.0 -0.6 Q 4.2 1.8, 6.4 -0.6\"/>\n        <path fill=\"none\" stroke=\"#231F1D\" stroke-width=\"1.45\" stroke-linecap=\"round\" d=\"M -2.0 3.0 Q 0 4.4, 2.0 3.0\"/>\n        <path fill=\"#FDE68A\" stroke=\"#231F1D\" stroke-width=\"1.2\" stroke-linecap=\"round\" stroke-linejoin=\"round\" d=\"M 11.4 -14.8 A 3.6 3.6 0 1 0 14.2 -9.4 A 3.2 3.2 0 0 1 11.4 -14.8 Z\"/>\n      </g>\n      <g class=\"earth-moon-face earth-moon-face-panic\">\n        <path fill=\"none\" stroke=\"#231F1D\" stroke-width=\"1.6\" stroke-linecap=\"round\" stroke-linejoin=\"round\" d=\"M -6.4 -2.8 L -2.4 -0.8 L -6.4 1.2\"/>\n        <path fill=\"none\" stroke=\"#231F1D\" stroke-width=\"1.6\" stroke-linecap=\"round\" stroke-linejoin=\"round\" d=\"M 6.4 -2.8 L 2.4 -0.8 L 6.4 1.2\"/>\n        <circle cx=\"0\" cy=\"3.8\" r=\"1.9\" fill=\"#3A1F1D\" stroke=\"#231F1D\" stroke-width=\"1.3\"/>\n      </g>\n      <path class=\"earth-moon-outline\" fill=\"none\" stroke=\"#231F1D\" stroke-width=\"2.4\" stroke-linecap=\"round\" stroke-linejoin=\"round\" d=\"M -5.4 -12.6 C -2.2 -13.6, 2.2 -13.6, 5.4 -12.6 L 8.8 -15.0 L 9.8 -10.0 A 14.0 14.0 0 1 1 -9.8 -10.0 L -8.8 -15.0 L -5.4 -12.6 Z\"/>\n    </g>\n  </g>\n\n  <g id=\"face-slot\" data-slot=\"expression\" data-center=\"100,89\" data-safe-box=\"70,76,60,26\"></g>\n\n  <g id=\"layer-accents\">\n    <g class=\"planet-sparkle\" stroke=\"#231F1D\" stroke-width=\"2.2\" stroke-linecap=\"round\" fill=\"none\">\n      <path d=\"M 30.3 43.4 L 29.7 56.6\"/>\n      <path d=\"M 24.4 47.4 L 35.6 52.8\"/>\n      <path d=\"M 24.9 53.3 L 35.1 46.7\"/>\n    </g>\n    <g class=\"planet-sparkle\" stroke=\"#231F1D\" stroke-width=\"2.2\" stroke-linecap=\"round\" fill=\"none\">\n      <path d=\"M 167.8 138.1 L 168.4 149.9\"/>\n      <path d=\"M 162.8 141.5 L 173.2 146.5\"/>\n      <path d=\"M 163.3 147.0 L 172.7 141.0\"/>\n    </g>\n  </g>\n</svg>", "mars": "<svg xmlns=\"http://www.w3.org/2000/svg\" viewBox=\"0 0 200 200\" width=\"200\" height=\"200\" class=\"solar-avatar planet-mars\" role=\"img\" aria-label=\"Mars base solar avatar\">\n  <title>Mars Base Avatar</title>\n  <desc>Fixed-color cat-eared Mars SVG avatar with fiery red surface, snow-white polar caps and rim lander, without expression features.</desc>\n  <defs>\n    <clipPath id=\"mars-body-clip\">\n      <path d=\"M 79 54 C 91 50.2, 109 50.2, 121 54 C 125 50.5, 128.5 47.6, 131.5 48.2 C 140 56, 155 74, 155 102 C 155 129.6, 130.4 152, 100 152 C 69.6 152, 45 129.6, 45 102 C 45 74, 60 56, 68.5 48.2 C 71.5 47.6, 75 50.5, 79 54 Z\"/>\n    </clipPath>\n    <style>\n      .planet-mars .planet-base {\n        fill: #EB4814;\n      }\n      .planet-mars .planet-cap {\n        fill: #FAF6F0;\n      }\n      .planet-mars .mars-crater {\n        fill: #B82E0A;\n        stroke: #231F1D;\n        stroke-width: 1.8;\n        stroke-linecap: round;\n        stroke-linejoin: round;\n      }\n      .planet-mars .planet-shadow {\n        fill: #BF330A;\n      }\n      .planet-mars .mars-probe-body {\n        fill: #C8CDD5;\n        stroke: #231F1D;\n        stroke-width: 1.9;\n        stroke-linecap: round;\n        stroke-linejoin: round;\n      }\n      .planet-mars .mars-probe-line {\n        fill: none;\n        stroke: #231F1D;\n        stroke-width: 1.9;\n        stroke-linecap: round;\n        stroke-linejoin: round;\n      }\n      .planet-mars .mars-probe-dot {\n        fill: #231F1D;\n      }\n      .planet-mars .mars-lander-body {\n        fill: #C8CDD5;\n        stroke: var(--avatar-outer-ink, #231F1D);\n        stroke-width: 1.9;\n        stroke-linecap: round;\n        stroke-linejoin: round;\n      }\n      .planet-mars .mars-lander-line {\n        fill: none;\n        stroke: var(--avatar-outer-ink, #231F1D);\n        stroke-width: 1.9;\n        stroke-linecap: round;\n        stroke-linejoin: round;\n      }\n      .planet-mars .planet-micro {\n        opacity: var(--avatar-micro-opacity, 1);\n      }\n      .planet-mars .planet-outline {\n        fill: none;\n        stroke: var(--avatar-ink, #231F1D);\n        stroke-width: var(--avatar-stroke-w, 3.2);\n        stroke-linecap: round;\n        stroke-linejoin: round;\n      }\n      .planet-mars .planet-tuck {\n        fill: none;\n        stroke: var(--avatar-ink, #231F1D);\n        stroke-width: calc(var(--avatar-stroke-w, 3.2) * 0.72);\n        stroke-linecap: round;\n        stroke-linejoin: round;\n      }\n      .planet-mars .planet-sparkle {\n        fill: none;\n        stroke: var(--avatar-outer-ink, #231F1D);\n        stroke-width: 2.2;\n        stroke-linecap: round;\n        opacity: var(--avatar-sparkle-opacity, 1);\n      }\n    </style>\n  </defs>\n\n  <g id=\"layer-ring-back\"></g>\n\n  <g id=\"layer-body\">\n    <path class=\"planet-base\" fill=\"#EB4814\" stroke=\"none\" d=\"M 79 54 C 91 50.2, 109 50.2, 121 54 C 125 50.5, 128.5 47.6, 131.5 48.2 C 140 56, 155 74, 155 102 C 155 129.6, 130.4 152, 100 152 C 69.6 152, 45 129.6, 45 102 C 45 74, 60 56, 68.5 48.2 C 71.5 47.6, 75 50.5, 79 54 Z\"/>\n  </g>\n\n  <g id=\"layer-surface\" clip-path=\"url(#mars-body-clip)\">\n    <path class=\"planet-shadow\" fill=\"#BF330A\" stroke=\"none\" d=\"M 38 130 C 68 140, 108 139, 134 121 S 152 100, 160 92 L 164 158 L 38 158 Z\"/>\n    <path class=\"planet-cap\" fill=\"#FAF6F0\" stroke=\"none\" d=\"M 74 45 L 126 45 L 126 58.5 C 117 61.2, 108 59.5, 100 60.8 S 83 59.5, 74 58.5 Z\"/>\n    <path class=\"planet-cap\" fill=\"#FAF6F0\" stroke=\"none\" d=\"M 58 141.5 C 74 139.6, 88 142.4, 100 140.8 S 126 140.0, 142 141.8 L 142 158 L 58 158 Z\"/>\n    <path class=\"mars-crater\" fill=\"#B82E0A\" stroke=\"#231F1D\" stroke-width=\"1.8\" stroke-linecap=\"round\" stroke-linejoin=\"round\" d=\"M 96 63.0 C 99.8 63.0, 102.8 64.9, 102.8 67.2 C 102.8 69.5, 99.8 71.4, 96 71.4 C 92.2 71.4, 89.2 69.5, 89.2 67.2 C 89.2 64.9, 92.2 63.0, 96 63.0 Z\"/>\n    <path class=\"mars-crater\" fill=\"#B82E0A\" stroke=\"#231F1D\" stroke-width=\"1.8\" stroke-linecap=\"round\" stroke-linejoin=\"round\" d=\"M 70 123.8 C 74.1 123.8, 77.5 125.9, 77.5 128.6 C 77.5 131.3, 74.1 133.4, 70 133.4 C 65.9 133.4, 62.5 131.3, 62.5 128.6 C 62.5 125.9, 65.9 123.8, 70 123.8 Z\"/>\n    <path class=\"mars-crater\" fill=\"#B82E0A\" stroke=\"#231F1D\" stroke-width=\"1.8\" stroke-linecap=\"round\" stroke-linejoin=\"round\" d=\"M 125 103.6 C 128.4 103.6, 131.2 105.6, 131.2 108.0 C 131.2 110.4, 128.4 112.4, 125 112.4 C 121.6 112.4, 118.8 110.4, 118.8 108.0 C 118.8 105.6, 121.6 103.6, 125 103.6 Z\"/>\n    <g class=\"planet-micro\">\n      <path class=\"mars-probe-body\" fill=\"#C8CDD5\" stroke=\"#231F1D\" stroke-width=\"1.8\" stroke-linecap=\"round\" stroke-linejoin=\"round\" d=\"M 60.5 108.0 L 69.8 106.4 L 71.2 114.2 L 61.9 115.8 Z\"/>\n      <circle class=\"mars-probe-dot\" fill=\"#231F1D\" cx=\"65.8\" cy=\"111.1\" r=\"1.4\"/>\n      <circle class=\"mars-probe-dot\" fill=\"#231F1D\" cx=\"63.5\" cy=\"116.6\" r=\"1.4\"/>\n      <circle class=\"mars-probe-dot\" fill=\"#231F1D\" cx=\"69.8\" cy=\"115.5\" r=\"1.4\"/>\n    </g>\n    <g class=\"planet-micro\">\n      <path class=\"mars-probe-line\" fill=\"none\" stroke=\"#231F1D\" stroke-width=\"1.8\" stroke-linecap=\"round\" stroke-linejoin=\"round\" d=\"M 131.5 123.5 L 134.8 119.8\"/>\n      <path class=\"mars-probe-body\" fill=\"#C8CDD5\" stroke=\"#231F1D\" stroke-width=\"1.8\" stroke-linecap=\"round\" stroke-linejoin=\"round\" d=\"M 122.4 126.2 L 131.0 122.3 L 133.2 127.2 L 124.6 131.1 Z\"/>\n      <circle class=\"mars-probe-dot\" fill=\"#231F1D\" cx=\"135.4\" cy=\"119.2\" r=\"1.4\"/>\n      <circle class=\"mars-probe-dot\" fill=\"#231F1D\" cx=\"126.1\" cy=\"131.5\" r=\"1.4\"/>\n      <circle class=\"mars-probe-dot\" fill=\"#231F1D\" cx=\"132.1\" cy=\"128.8\" r=\"1.4\"/>\n    </g>\n  </g>\n\n  <g id=\"layer-outline\">\n    <path class=\"planet-outline\" fill=\"none\" stroke=\"#231F1D\" stroke-width=\"3.2\" stroke-linecap=\"round\" stroke-linejoin=\"round\" d=\"M 79 54 C 91 50.2, 109 50.2, 121 54 C 125 50.5, 128.5 47.6, 131.5 48.2 C 140 56, 155 74, 155 102 C 155 129.6, 130.4 152, 100 152 C 69.6 152, 45 129.6, 45 102 C 45 74, 60 56, 68.5 48.2 C 71.5 47.6, 75 50.5, 79 54 Z\"/>\n    <path class=\"planet-tuck\" fill=\"none\" stroke=\"#231F1D\" stroke-width=\"2.3\" stroke-linecap=\"round\" stroke-linejoin=\"round\" d=\"M 77.2 54.6 L 79 54\"/>\n    <path class=\"planet-tuck\" fill=\"none\" stroke=\"#231F1D\" stroke-width=\"2.3\" stroke-linecap=\"round\" stroke-linejoin=\"round\" d=\"M 121 54 L 122.8 54.6\"/>\n  </g>\n\n  <g id=\"layer-ring-front\">\n    <g class=\"mars-lander planet-micro\">\n      <path class=\"mars-lander-line\" fill=\"none\" stroke=\"#231F1D\" stroke-width=\"1.9\" stroke-linecap=\"round\" stroke-linejoin=\"round\" d=\"M 55.2 63.0 L 61.5 65.5\"/>\n      <path class=\"mars-lander-line\" fill=\"none\" stroke=\"#231F1D\" stroke-width=\"1.9\" stroke-linecap=\"round\" stroke-linejoin=\"round\" d=\"M 50.5 70.0 L 54.0 75.5\"/>\n      <path class=\"mars-lander-line\" fill=\"none\" stroke=\"#231F1D\" stroke-width=\"1.9\" stroke-linecap=\"round\" stroke-linejoin=\"round\" d=\"M 47.6 63.3 L 43.2 60.4\"/>\n      <path class=\"mars-lander-body\" fill=\"#C8CDD5\" stroke=\"#231F1D\" stroke-width=\"1.9\" stroke-linecap=\"round\" stroke-linejoin=\"round\" d=\"M 38.6 61.2 L 42.6 55.8 L 44.6 61.2 Z\"/>\n      <path class=\"mars-lander-body\" fill=\"#C8CDD5\" stroke=\"#231F1D\" stroke-width=\"1.9\" stroke-linecap=\"round\" stroke-linejoin=\"round\" d=\"M 48.8 61.4 C 51.6 60.0, 55.2 61.3, 56.5 63.9 C 57.7 66.5, 56.2 69.6, 53.4 70.9 C 50.6 72.3, 47.0 71.0, 45.7 68.4 C 44.5 65.8, 46.0 62.7, 48.8 61.4 Z\"/>\n    </g>\n    <g class=\"orbit-actor permanent-moon planet-micro\" data-orbit-id=\"phobos\" data-orbit-cx=\"100\" data-orbit-cy=\"102\" data-orbit-rx=\"68\" data-orbit-ry=\"19.88\" data-orbit-inclination=\"73\" data-orbit-tilt=\"16\" data-orbit-ecc=\"0.02\" data-orbit-speed=\"1.85\" data-orbit-phase=\"0.279\" data-orbit-base-x=\"0\" data-orbit-base-y=\"0\" data-orbit-depth-scale=\"0.24\" transform=\"translate(160.343, 125.222) scale(1.069)\">\n      <path class=\"mars-phobos-base\" fill=\"#C4B5A5\" stroke=\"none\" d=\"M 0.00 -3.00 C 2.03 -3.00, 3.70 -1.36, 3.70 0.28 C 3.70 2.12, 2.28 3.30, 0.24 3.30 C -2.12 3.30, -4.27 1.64, -4.27 -0.20 C -4.27 -1.84, -2.36 -3.00, 0.00 -3.00 Z\"/>\n      <path class=\"mars-phobos-shade\" fill=\"#9E8E7E\" stroke=\"none\" d=\"M 3.38 -0.50 C 3.70 1.30, 2.28 3.25, 0.24 3.30 C -1.67 3.30, -3.32 2.30, -3.97 1.00 C -1.42 1.70, 1.33 1.25, 3.38 -0.50 Z\"/>\n      <circle class=\"mars-phobos-crater\" cx=\"-1.42\" cy=\"-0.50\" r=\"1.0\" fill=\"#8C7B6B\" stroke=\"none\"/>\n      <path class=\"mars-phobos-outline\" fill=\"none\" stroke=\"#231F1D\" stroke-width=\"1.7\" stroke-linecap=\"round\" stroke-linejoin=\"round\" d=\"M 0.00 -3.00 C 2.03 -3.00, 3.70 -1.36, 3.70 0.28 C 3.70 2.12, 2.28 3.30, 0.24 3.30 C -2.12 3.30, -4.27 1.64, -4.27 -0.20 C -4.27 -1.84, -2.36 -3.00, 0.00 -3.00 Z\"/>\n    </g>\n    <g class=\"orbit-actor permanent-moon planet-micro\" data-orbit-id=\"deimos\" data-orbit-cx=\"100\" data-orbit-cy=\"102\" data-orbit-rx=\"86\" data-orbit-ry=\"37.7\" data-orbit-inclination=\"64\" data-orbit-tilt=\"-12\" data-orbit-ecc=\"0.01\" data-orbit-speed=\"0.56\" data-orbit-phase=\"2.862\" data-orbit-base-x=\"0\" data-orbit-base-y=\"0\" data-orbit-depth-scale=\"0.16\" transform=\"translate(20.669, 129.283) scale(1.043)\">\n      <path class=\"mars-deimos-base\" fill=\"#D6C7B8\" stroke=\"none\" d=\"M 0.00 -2.10 C 1.40 -2.10, 2.55 -0.87, 2.55 0.26 C 2.55 1.53, 1.65 2.26, 0.25 2.26 C -1.37 2.26, -2.93 1.03, -2.93 -0.24 C -2.93 -1.37, -1.63 -2.10, 0.00 -2.10 Z\"/>\n      <path class=\"mars-deimos-shade\" fill=\"#B5A495\" stroke=\"none\" d=\"M 2.37 -0.24 C 2.55 1.03, 1.65 2.26, 0.25 2.26 C -1.00 2.26, -2.15 1.60, -2.60 0.70 C -0.80 1.16, 1.00 0.84, 2.37 -0.24 Z\"/>\n      <path class=\"mars-deimos-outline\" fill=\"none\" stroke=\"#231F1D\" stroke-width=\"1.6\" stroke-linecap=\"round\" stroke-linejoin=\"round\" d=\"M 0.00 -2.10 C 1.40 -2.10, 2.55 -0.87, 2.55 0.26 C 2.55 1.53, 1.65 2.26, 0.25 2.26 C -1.37 2.26, -2.93 1.03, -2.93 -0.24 C -2.93 -1.37, -1.63 -2.10, 0.00 -2.10 Z\"/>\n    </g>\n  </g>\n\n  <g id=\"face-slot\" data-slot=\"expression\" data-center=\"100,89\" data-safe-box=\"68,76,64,26\"></g>\n\n  <g id=\"layer-accents\">\n    <g class=\"planet-sparkle\" stroke=\"#231F1D\" stroke-width=\"2.2\" stroke-linecap=\"round\" fill=\"none\">\n      <path d=\"M 167.8 41.6 L 168.4 54.4\"/>\n      <path d=\"M 162.8 45.2 L 173.2 50.6\"/>\n      <path d=\"M 163.3 50.9 L 172.7 44.9\"/>\n    </g>\n    <g class=\"planet-sparkle\" stroke=\"#231F1D\" stroke-width=\"2.2\" stroke-linecap=\"round\" fill=\"none\">\n      <path d=\"M 30.3 141.6 L 29.7 154.4\"/>\n      <path d=\"M 24.4 145.4 L 35.6 150.6\"/>\n      <path d=\"M 24.9 151.1 L 35.1 144.9\"/>\n    </g>\n  </g>\n</svg>", "jupiter": "<svg xmlns=\"http://www.w3.org/2000/svg\" viewBox=\"0 0 200 200\" width=\"200\" height=\"200\" class=\"solar-avatar planet-jupiter\" role=\"img\" aria-label=\"Jupiter base solar avatar\">\n  <title>Jupiter Base Avatar</title>\n  <desc>Themeable cat-eared Jupiter SVG avatar without expression features.</desc>\n  <defs>\n    <clipPath id=\"jupiter-body-clip\">\n      <path d=\"M 79 54 C 91 50.2, 109 50.2, 121 54 C 125 50.5, 128.5 47.6, 131.5 48.2 C 140 56, 155 74, 155 102 C 155 129.6, 130.4 152, 100 152 C 69.6 152, 45 129.6, 45 102 C 45 74, 60 56, 68.5 48.2 C 71.5 47.6, 75 50.5, 79 54 Z\"/>\n    </clipPath>\n    <style>\n      .planet-jupiter .planet-base {\n        fill: #F3ECE0;\n      }\n      .planet-jupiter .planet-band-bold {\n        fill: #F0741D;\n      }\n      .planet-jupiter .planet-band-soft {\n        fill: #F2A463;\n      }\n      .planet-jupiter .planet-spot {\n        fill: #D65812;\n      }\n      .planet-jupiter .planet-shadow {\n        fill: #E5D9C7;\n      }\n      .planet-jupiter .planet-outline {\n        fill: none;\n        stroke: var(--avatar-ink, #231F1D);\n        stroke-width: var(--avatar-stroke-w, 3.2);\n        stroke-linecap: round;\n        stroke-linejoin: round;\n      }\n      .planet-jupiter .planet-tuck {\n        fill: none;\n        stroke: var(--avatar-ink, #231F1D);\n        stroke-width: calc(var(--avatar-stroke-w, 3.2) * 0.72);\n        stroke-linecap: round;\n        stroke-linejoin: round;\n      }\n      .planet-jupiter .planet-micro {\n        opacity: var(--avatar-micro-opacity, 1);\n      }\n      .planet-jupiter .planet-sparkle {\n        fill: none;\n        stroke: var(--avatar-outer-ink, #231F1D);\n        stroke-width: 2.2;\n        stroke-linecap: round;\n        opacity: var(--avatar-sparkle-opacity, 1);\n      }\n    </style>\n  </defs>\n\n  <g id=\"layer-ring-back\">\n    <g class=\"orbit-actor permanent-moon planet-micro\" data-orbit-id=\"europa\" data-orbit-cx=\"100\" data-orbit-cy=\"102\" data-orbit-rx=\"78\" data-orbit-ry=\"24.1\" data-orbit-inclination=\"72\" data-orbit-tilt=\"-14\" data-orbit-ecc=\"0.01\" data-orbit-speed=\"0.8\" data-orbit-phase=\"3.578\" data-orbit-base-x=\"0\" data-orbit-base-y=\"0\" data-orbit-depth-scale=\"0.2\" transform=\"translate(28.304, 109.571) scale(0.917)\">\n      <circle class=\"jupiter-europa-base\" cx=\"0\" cy=\"0\" r=\"4.0\" fill=\"#E0F2FE\" stroke=\"none\"/>\n      <path class=\"jupiter-europa-crack\" fill=\"none\" stroke=\"#C2410C\" stroke-width=\"1.1\" stroke-linecap=\"round\" d=\"M -2.64 -1.20 Q -0.04 0.00, 2.76 -0.60\"/>\n      <path class=\"jupiter-europa-crack\" fill=\"none\" stroke=\"#C2410C\" stroke-width=\"1.0\" stroke-linecap=\"round\" d=\"M -1.24 2.00 Q 0.56 0.80, 2.36 1.70\"/>\n      <circle class=\"jupiter-europa-outline\" cx=\"0\" cy=\"0\" r=\"4.0\" fill=\"none\" stroke=\"#231F1D\" stroke-width=\"1.7\"/>\n    </g>\n  </g>\n\n  <g id=\"layer-body\">\n    <path class=\"planet-base\" fill=\"#F3ECE0\" stroke=\"none\" d=\"M 79 54 C 91 50.2, 109 50.2, 121 54 C 125 50.5, 128.5 47.6, 131.5 48.2 C 140 56, 155 74, 155 102 C 155 129.6, 130.4 152, 100 152 C 69.6 152, 45 129.6, 45 102 C 45 74, 60 56, 68.5 48.2 C 71.5 47.6, 75 50.5, 79 54 Z\"/>\n  </g>\n\n  <g id=\"layer-surface\" clip-path=\"url(#jupiter-body-clip)\">\n    <path class=\"planet-band-bold\" fill=\"#F0741D\" stroke=\"none\" d=\"M 38 57.6 C 64 56.2, 86 58.6, 106 57.2 S 142 56.4, 162 57.8 L 162 72.2 C 138 73.6, 114 70.8, 92 72.2 S 54 73.4, 38 71.8 Z\"/>\n    <path class=\"planet-band-soft\" fill=\"#F2A463\" stroke=\"none\" d=\"M 38 74.2 C 62 75.6, 86 73.2, 108 74.6 S 144 75.6, 162 74.4 L 162 78.8 C 138 80.0, 114 77.6, 92 78.8 S 56 80.0, 38 78.6 Z\"/>\n    <path class=\"planet-band-bold\" fill=\"#F0741D\" stroke=\"none\" d=\"M 38 104.8 C 62 106.4, 84 103.6, 106 105.0 S 142 106.2, 162 104.6 L 162 121.4 C 146 124.0, 132 125.8, 116 125.8 S 86 119.6, 68 118.2 C 54 117.2, 44 118.0, 38 117.2 Z\"/>\n    <path class=\"planet-band-soft\" fill=\"#F2A463\" stroke=\"none\" d=\"M 55 113.0 C 69 112.4, 82 114.2, 95 113.8 C 97.0 113.7, 98.2 114.4, 98.0 115.4 C 97.8 116.4, 96.4 117.0, 94.4 117.0 C 81 117.2, 67 115.6, 54 116.2 C 52.2 116.2, 51.0 115.4, 51.0 114.5 C 51.0 113.6, 52.8 113.1, 55 113.0 Z\"/>\n    <path class=\"planet-spot\" fill=\"#D65812\" stroke=\"none\" d=\"M 116 110.4 C 125.7 110.4, 133.5 113.4, 133.5 117.2 C 133.5 121.0, 125.7 124.0, 116 124.0 C 106.3 124.0, 98.5 121.0, 98.5 117.2 C 98.5 113.4, 106.3 110.4, 116 110.4 Z\"/>\n    <path class=\"planet-band-soft\" fill=\"#F2A463\" stroke=\"none\" d=\"M 104.5 113.2 C 109.5 113.2, 115.5 111.6, 120.5 111.6 C 122.0 111.6, 122.0 113.0, 120.5 113.0 C 115.5 113.0, 109.5 114.8, 104.5 114.8 C 103.0 114.8, 103.0 113.2, 104.5 113.2 Z\"/>\n    <path class=\"planet-band-bold\" fill=\"#F0741D\" stroke=\"none\" d=\"M 38 135.8 C 64 137.4, 88 134.8, 110 136.2 S 144 137.4, 162 135.8 L 162 145.6 C 140 147.0, 114 144.4, 92 145.8 S 54 147.2, 38 145.6 Z\"/>\n    <path class=\"planet-shadow\" fill=\"#E5D9C7\" stroke=\"none\" d=\"M 38 148.0 C 64 149.2, 88 147.4, 112 148.6 S 144 149.4, 162 148.0 L 162 158 L 38 158 Z\"/>\n  </g>\n\n  <g id=\"layer-outline\">\n    <path class=\"planet-outline\" fill=\"none\" stroke=\"#231F1D\" stroke-width=\"3.2\" stroke-linecap=\"round\" stroke-linejoin=\"round\" d=\"M 79 54 C 91 50.2, 109 50.2, 121 54 C 125 50.5, 128.5 47.6, 131.5 48.2 C 140 56, 155 74, 155 102 C 155 129.6, 130.4 152, 100 152 C 69.6 152, 45 129.6, 45 102 C 45 74, 60 56, 68.5 48.2 C 71.5 47.6, 75 50.5, 79 54 Z\"/>\n    <path class=\"planet-tuck\" fill=\"none\" stroke=\"#231F1D\" stroke-width=\"2.3\" stroke-linecap=\"round\" stroke-linejoin=\"round\" d=\"M 77.2 54.6 L 79 54\"/>\n    <path class=\"planet-tuck\" fill=\"none\" stroke=\"#231F1D\" stroke-width=\"2.3\" stroke-linecap=\"round\" stroke-linejoin=\"round\" d=\"M 121 54 L 122.8 54.6\"/>\n  </g>\n\n  <g id=\"layer-ring-front\">\n    <g class=\"orbit-actor permanent-moon planet-micro\" data-orbit-id=\"io\" data-orbit-cx=\"100\" data-orbit-cy=\"102\" data-orbit-rx=\"68\" data-orbit-ry=\"18.74\" data-orbit-inclination=\"74\" data-orbit-tilt=\"-14\" data-orbit-ecc=\"0\" data-orbit-speed=\"1.6\" data-orbit-phase=\"2.862\" data-orbit-base-x=\"0\" data-orbit-base-y=\"0\" data-orbit-depth-scale=\"0.22\" transform=\"translate(37.826, 122.826) scale(1.061)\">\n      <circle class=\"jupiter-io-base\" cx=\"0\" cy=\"0\" r=\"4.6\" fill=\"#FDE047\" stroke=\"none\"/>\n      <circle class=\"jupiter-io-spot\" cx=\"1.52\" cy=\"-1.21\" r=\"1.1\" fill=\"#EA580C\" stroke=\"none\"/>\n      <circle class=\"jupiter-io-spot\" cx=\"-1.78\" cy=\"1.49\" r=\"0.85\" fill=\"#EA580C\" stroke=\"none\"/>\n      <circle class=\"jupiter-io-outline\" cx=\"0\" cy=\"0\" r=\"4.6\" fill=\"none\" stroke=\"#231F1D\" stroke-width=\"1.8\"/>\n    </g>\n    <g class=\"orbit-actor permanent-moon planet-micro\" data-orbit-id=\"ganymede\" data-orbit-cx=\"100\" data-orbit-cy=\"102\" data-orbit-rx=\"88\" data-orbit-ry=\"30.1\" data-orbit-inclination=\"70\" data-orbit-tilt=\"-14\" data-orbit-ecc=\"0\" data-orbit-speed=\"0.4\" data-orbit-phase=\"0.419\" data-orbit-base-x=\"0\" data-orbit-base-y=\"0\" data-orbit-depth-scale=\"0.18\" transform=\"translate(180.965, 94.431) scale(1.073)\">\n      <circle class=\"jupiter-ganymede-base\" cx=\"0\" cy=\"0\" r=\"5.2\" fill=\"#D6D3D1\" stroke=\"none\"/>\n      <path class=\"jupiter-ganymede-shade\" fill=\"#A8A29E\" stroke=\"none\" d=\"M 4.50 -2.60 A 5.2 5.2 0 0 1 -3.34 3.98 A 6.5 6.5 0 0 0 4.50 -2.60 Z\"/>\n      <circle class=\"jupiter-ganymede-crater\" cx=\"-1.69\" cy=\"-1.62\" r=\"1.1\" fill=\"#F5F5F4\" stroke=\"none\"/>\n      <circle class=\"jupiter-ganymede-outline\" cx=\"0\" cy=\"0\" r=\"5.2\" fill=\"none\" stroke=\"#231F1D\" stroke-width=\"1.9\"/>\n    </g>\n  </g>\n\n  <g id=\"face-slot\" data-slot=\"expression\" data-center=\"100,92\" data-safe-box=\"68,78,64,26\"></g>\n\n  <g id=\"layer-accents\">\n    <g class=\"planet-sparkle\" stroke=\"#231F1D\" stroke-width=\"2.2\" stroke-linecap=\"round\" fill=\"none\">\n      <path d=\"M 166.3 37.6 L 165.7 50.4\"/>\n      <path d=\"M 160.5 41.4 L 171.5 46.6\"/>\n      <path d=\"M 161.0 47.2 L 171.0 40.8\"/>\n    </g>\n    <g class=\"planet-sparkle\" stroke=\"#231F1D\" stroke-width=\"2.2\" stroke-linecap=\"round\" fill=\"none\">\n      <path d=\"M 29.7 140.0 L 30.3 152.0\"/>\n      <path d=\"M 24.6 143.5 L 35.4 148.5\"/>\n      <path d=\"M 25.1 149.1 L 34.9 142.9\"/>\n    </g>\n  </g>\n</svg>", "saturn": "<svg xmlns=\"http://www.w3.org/2000/svg\" viewBox=\"0 0 200 200\" width=\"200\" height=\"200\" class=\"solar-avatar planet-saturn\" role=\"img\" aria-label=\"Saturn base solar avatar\">\n  <title>Saturn Base Avatar</title>\n  <desc>Themeable cat-eared Saturn SVG avatar without expression features.</desc>\n  <defs>\n    <clipPath id=\"saturn-body-clip\">\n      <path d=\"M 79 54 C 91 50.2, 109 50.2, 121 54 C 125 50.5, 128.5 47.6, 131.5 48.2 C 140 56, 155 74, 155 102 C 155 129.6, 130.4 152, 100 152 C 69.6 152, 45 129.6, 45 102 C 45 74, 60 56, 68.5 48.2 C 71.5 47.6, 75 50.5, 79 54 Z\"/>\n    </clipPath>\n    <style>\n      .planet-saturn .planet-base {\n        fill: #F6EFE4;\n      }\n      .planet-saturn .planet-band-warm {\n        fill: #F2D7B5;\n      }\n      .planet-saturn .planet-band-warm-soft {\n        fill: #F7E5CD;\n      }\n      .planet-saturn .planet-band-cool {\n        fill: #E5E1E2;\n      }\n      .planet-saturn .planet-shadow {\n        fill: #DCD8DB;\n      }\n      .planet-saturn .planet-outline {\n        fill: none;\n        stroke: var(--avatar-ink, #231F1D);\n        stroke-width: var(--avatar-stroke-w, 3.2);\n        stroke-linecap: round;\n        stroke-linejoin: round;\n      }\n      .planet-saturn .planet-tuck {\n        fill: none;\n        stroke: var(--avatar-ink, #231F1D);\n        stroke-width: calc(var(--avatar-stroke-w, 3.2) * 0.72);\n        stroke-linecap: round;\n        stroke-linejoin: round;\n      }\n      .planet-saturn .planet-ring {\n        fill: none;\n        stroke: var(--avatar-ring-stroke, #231F1D);\n        stroke-linecap: round;\n        stroke-linejoin: round;\n      }\n      .planet-saturn .planet-ring-gap {\n        fill: none;\n        stroke: var(--avatar-ring-gap, #231F1D);\n        stroke-linecap: round;\n        stroke-linejoin: round;\n      }\n      .planet-saturn .planet-micro {\n        opacity: var(--avatar-micro-opacity, 1);\n      }\n      .planet-saturn .planet-sparkle {\n        fill: none;\n        stroke: var(--avatar-outer-ink, #231F1D);\n        stroke-width: 2.2;\n        stroke-linecap: round;\n        opacity: var(--avatar-sparkle-opacity, 1);\n      }\n    </style>\n  </defs>\n\n  <g id=\"layer-ring-back\">\n    <g class=\"planet-ring-group planet-ring-back\" data-ring-enabled=\"1\" data-ring-style=\"cassini\" data-ring-cx=\"99\" data-ring-cy=\"105\" data-ring-rx=\"78.5\" data-ring-ry=\"19.26\" data-ring-inclination=\"75.8\" data-ring-tilt=\"-26.7\" data-ring-band-width=\"11\" data-ring-stroke-width=\"2.1\" data-ring-stroke-color=\"\" data-ring-fill-color=\"#F6E5CA\" data-ring-opacity=\"1\" data-ring-outer-fill-color=\"#E7CEA9\">\n      <path class=\"planet-ring-band planet-ring-band-b\" fill=\"#F6E5CA\" fill-opacity=\"0.96\" stroke=\"none\" d=\"M 28.83 140.29 A 78.54 19.27 -26.7 0 1 169.17 69.71 L 164.22 72.2 A 73 17.91 -26.7 0 0 33.78 137.8 Z\"/>\n      <path class=\"planet-ring-band planet-ring-band-a\" fill=\"#E7CEA9\" fill-opacity=\"0.94\" stroke=\"none\" d=\"M 23.96 142.74 A 84 20.61 -26.7 0 1 174.04 67.26 L 170.74 68.92 A 80.3 19.7 -26.7 0 0 27.26 141.08 Z\"/>\n      <g class=\"planet-micro\">\n        <path class=\"planet-ring-sheen\" fill=\"none\" stroke=\"#FFFDF8\" stroke-opacity=\"0.62\" stroke-width=\"1.25\" stroke-linecap=\"round\" d=\"M 31.31 139.04 A 75.77 18.59 -26.7 0 1 166.69 70.96\"/>\n      </g>\n      <path class=\"planet-ring-gap\" fill=\"none\" stroke=\"#231F1D\" stroke-width=\"1.27\" stroke-linecap=\"round\" stroke-linejoin=\"round\" d=\"M 28.05 140.68 A 79.42 19.49 -26.7 0 1 169.95 69.32\"/>\n      <path class=\"planet-ring planet-ring-edge-outer\" fill=\"none\" stroke=\"#231F1D\" stroke-width=\"2.1\" stroke-linecap=\"round\" stroke-linejoin=\"round\" d=\"M 23.96 142.74 A 84 20.61 -26.7 0 1 174.04 67.26\"/>\n      <path class=\"planet-ring planet-ring-edge-inner\" fill=\"none\" stroke=\"#231F1D\" stroke-width=\"1.72\" stroke-linecap=\"round\" stroke-linejoin=\"round\" d=\"M 33.78 137.8 A 73 17.91 -26.7 0 1 164.22 72.2\"/>\n    </g>\n    <g class=\"orbit-actor permanent-moon planet-micro\" data-orbit-id=\"titan\" data-orbit-cx=\"99\" data-orbit-cy=\"105\" data-orbit-rx=\"94.5\" data-orbit-ry=\"45.81\" data-orbit-inclination=\"61\" data-orbit-tilt=\"-26.7\" data-orbit-ecc=\"0\" data-orbit-speed=\"0.52\" data-orbit-phase=\"-0.558\" data-orbit-base-x=\"0\" data-orbit-base-y=\"0\" data-orbit-depth-scale=\"0.22\" transform=\"translate(159.688, 47.304) scale(0.883)\">\n      <circle class=\"saturn-titan-halo\" cx=\"0\" cy=\"0\" r=\"7.8\" fill=\"#FDE68A\" fill-opacity=\"0.32\" stroke=\"none\"/>\n      <circle class=\"saturn-titan-base\" cx=\"0\" cy=\"0\" r=\"5.8\" fill=\"#F4B860\" stroke=\"none\"/>\n      <path class=\"saturn-titan-shade\" fill=\"#D98C36\" stroke=\"none\" d=\"M 5.02 -2.90 A 5.8 5.8 0 0 1 -3.73 4.44 A 7.25 7.25 0 0 0 5.02 -2.90 Z\"/>\n      <path class=\"saturn-titan-haze\" fill=\"none\" stroke=\"#FDE68A\" stroke-width=\"1.5\" stroke-linecap=\"round\" d=\"M -4.79 -0.84 A 4.8 4.8 0 0 1 -0.42 -4.84\"/>\n      <circle class=\"saturn-titan-outline\" cx=\"0\" cy=\"0\" r=\"5.8\" fill=\"none\" stroke=\"#231F1D\" stroke-width=\"2.0\"/>\n    </g>\n  </g>\n\n  <g id=\"layer-body\">\n    <path class=\"planet-base\" fill=\"#F6EFE4\" stroke=\"none\" d=\"M 79 54 C 91 50.2, 109 50.2, 121 54 C 125 50.5, 128.5 47.6, 131.5 48.2 C 140 56, 155 74, 155 102 C 155 129.6, 130.4 152, 100 152 C 69.6 152, 45 129.6, 45 102 C 45 74, 60 56, 68.5 48.2 C 71.5 47.6, 75 50.5, 79 54 Z\"/>\n  </g>\n\n  <g id=\"layer-surface\" clip-path=\"url(#saturn-body-clip)\">\n    <path class=\"planet-band-cool\" fill=\"#E5E1E2\" stroke=\"none\" d=\"M 38 42 L 162 42 L 162 60.5 C 138 62.6, 114 58.2, 92 60.4 C 72 62.2, 54 60.4, 38 59 Z\"/>\n    <path class=\"planet-band-warm-soft\" fill=\"#F7E5CD\" stroke=\"none\" d=\"M 38 62.2 C 58 64, 82 60.6, 104 62.8 C 126 64.8, 146 61.8, 162 63.2 L 162 74.4 C 142 76.2, 120 72.8, 98 74 C 76 75.2, 56 72.4, 38 73.8 Z\"/>\n    <path class=\"planet-band-cool\" fill=\"#E5E1E2\" stroke=\"none\" d=\"M 38 97.4 C 58 99.6, 82 96, 106 98.4 C 128 100.4, 146 97.4, 162 99 L 162 109.8 C 142 111.6, 118 108.6, 94 110.2 C 72 111.6, 54 109.2, 38 110.4 Z\"/>\n    <path class=\"planet-band-warm\" fill=\"#F2D7B5\" stroke=\"none\" d=\"M 38 112.2 C 58 110.6, 84 114.4, 108 112.2 C 130 110.2, 148 113.6, 162 112.2 L 162 132.2 C 140 134.4, 116 130.2, 92 132.4 C 70 134.2, 52 131, 38 132.4 Z\"/>\n    <path class=\"planet-shadow\" fill=\"#DCD8DB\" stroke=\"none\" d=\"M 38 140.2 C 62 142.8, 88 139.4, 112 141.6 C 134 143.4, 150 140.2, 162 141.2 L 162 158 L 38 158 Z\"/>\n  </g>\n\n  <g id=\"layer-outline\">\n    <path class=\"planet-outline\" fill=\"none\" stroke=\"#231F1D\" stroke-width=\"3.2\" stroke-linecap=\"round\" stroke-linejoin=\"round\" d=\"M 79 54 C 91 50.2, 109 50.2, 121 54 C 125 50.5, 128.5 47.6, 131.5 48.2 C 140 56, 155 74, 155 102 C 155 129.6, 130.4 152, 100 152 C 69.6 152, 45 129.6, 45 102 C 45 74, 60 56, 68.5 48.2 C 71.5 47.6, 75 50.5, 79 54 Z\"/>\n    <path class=\"planet-tuck\" fill=\"none\" stroke=\"#231F1D\" stroke-width=\"2.3\" stroke-linecap=\"round\" stroke-linejoin=\"round\" d=\"M 77.2 54.6 L 79 54\"/>\n    <path class=\"planet-tuck\" fill=\"none\" stroke=\"#231F1D\" stroke-width=\"2.3\" stroke-linecap=\"round\" stroke-linejoin=\"round\" d=\"M 121 54 L 122.8 54.6\"/>\n  </g>\n\n  <g id=\"layer-ring-front\">\n    <g class=\"planet-ring-group planet-ring-front\" data-ring-enabled=\"1\" data-ring-style=\"cassini\" data-ring-cx=\"99\" data-ring-cy=\"105\" data-ring-rx=\"78.5\" data-ring-ry=\"19.26\" data-ring-inclination=\"75.8\" data-ring-tilt=\"-26.7\" data-ring-band-width=\"11\" data-ring-stroke-width=\"2.1\" data-ring-stroke-color=\"\" data-ring-fill-color=\"#F6E5CA\" data-ring-opacity=\"1\" data-ring-outer-fill-color=\"#E7CEA9\">\n      <path class=\"planet-ring-band planet-ring-band-b\" fill=\"#F6E5CA\" fill-opacity=\"0.96\" stroke=\"none\" d=\"M 169.17 69.71 A 78.54 19.27 -26.7 0 1 28.83 140.29 L 33.78 137.8 A 73 17.91 -26.7 0 0 164.22 72.2 Z\"/>\n      <path class=\"planet-ring-band planet-ring-band-a\" fill=\"#E7CEA9\" fill-opacity=\"0.94\" stroke=\"none\" d=\"M 174.04 67.26 A 84 20.61 -26.7 0 1 23.96 142.74 L 27.26 141.08 A 80.3 19.7 -26.7 0 0 170.74 68.92 Z\"/>\n      <g class=\"planet-micro\">\n        <path class=\"planet-ring-sheen\" fill=\"none\" stroke=\"#FFFDF8\" stroke-opacity=\"0.66\" stroke-width=\"1.25\" stroke-linecap=\"round\" d=\"M 166.69 70.96 A 75.77 18.59 -26.7 0 1 31.31 139.04\"/>\n      </g>\n      <path class=\"planet-ring-gap\" fill=\"none\" stroke=\"#231F1D\" stroke-width=\"1.27\" stroke-linecap=\"round\" stroke-linejoin=\"round\" d=\"M 169.95 69.32 A 79.42 19.49 -26.7 0 1 28.05 140.68\"/>\n      <path class=\"planet-ring planet-ring-edge-outer\" fill=\"none\" stroke=\"#231F1D\" stroke-width=\"2.1\" stroke-linecap=\"round\" stroke-linejoin=\"round\" d=\"M 174.04 67.26 A 84 20.61 -26.7 0 1 23.96 142.74\"/>\n      <path class=\"planet-ring planet-ring-edge-inner\" fill=\"none\" stroke=\"#231F1D\" stroke-width=\"1.72\" stroke-linecap=\"round\" stroke-linejoin=\"round\" d=\"M 164.22 72.2 A 73 17.91 -26.7 0 1 33.78 137.8\"/>\n    </g>\n    <g class=\"orbit-actor permanent-moon planet-micro\" data-orbit-id=\"enceladus\" data-orbit-cx=\"99\" data-orbit-cy=\"105\" data-orbit-rx=\"91\" data-orbit-ry=\"34.09\" data-orbit-inclination=\"68\" data-orbit-tilt=\"-26.7\" data-orbit-ecc=\"0\" data-orbit-speed=\"1.28\" data-orbit-phase=\"2.758\" data-orbit-base-x=\"0\" data-orbit-base-y=\"0\" data-orbit-depth-scale=\"0.2\" transform=\"translate(29.362, 154.32) scale(1.075)\">\n      <circle class=\"saturn-enceladus-halo\" cx=\"0\" cy=\"0\" r=\"6.0\" fill=\"#93E5FF\" fill-opacity=\"0.28\" stroke=\"none\"/>\n      <circle class=\"saturn-enceladus-base\" cx=\"0\" cy=\"0\" r=\"4.4\" fill=\"#E8FBFF\" stroke=\"none\"/>\n      <path class=\"saturn-enceladus-shade\" fill=\"#7DD3FC\" stroke=\"none\" d=\"M 3.81 -2.20 A 4.4 4.4 0 0 1 -2.83 3.37 A 5.5 5.5 0 0 0 3.81 -2.20 Z\"/>\n      <circle class=\"saturn-enceladus-outline\" cx=\"0\" cy=\"0\" r=\"4.4\" fill=\"none\" stroke=\"#231F1D\" stroke-width=\"1.9\"/>\n      <circle class=\"saturn-enceladus-plume\" cx=\"-7.0\" cy=\"3.2\" r=\"1.25\" fill=\"#93E5FF\" stroke=\"#231F1D\" stroke-width=\"1.1\"/>\n      <circle class=\"saturn-enceladus-plume\" cx=\"-9.5\" cy=\"5.9\" r=\"0.9\" fill=\"#E8FBFF\" stroke=\"#231F1D\" stroke-width=\"1.0\"/>\n    </g>\n  </g>\n\n  <g id=\"face-slot\" data-slot=\"expression\" data-center=\"100,85\" data-safe-box=\"68,72,64,26\"></g>\n\n  <g id=\"layer-accents\">\n    <g class=\"planet-sparkle\" stroke=\"#231F1D\" stroke-width=\"2.2\" stroke-linecap=\"round\" fill=\"none\">\n      <path d=\"M 30.3 36.2 L 29.6 49.4\"/>\n      <path d=\"M 24.4 40.3 L 35.6 45.7\"/>\n      <path d=\"M 24.9 46.3 L 35.1 39.6\"/>\n    </g>\n    <g class=\"planet-sparkle\" stroke=\"#231F1D\" stroke-width=\"2.2\" stroke-linecap=\"round\" fill=\"none\">\n      <path d=\"M 167.8 147.6 L 168.4 159.4\"/>\n      <path d=\"M 162.8 151.0 L 173.2 156.0\"/>\n      <path d=\"M 163.3 156.5 L 172.7 150.5\"/>\n    </g>\n  </g>\n</svg>", "uranus": "<svg xmlns=\"http://www.w3.org/2000/svg\" viewBox=\"0 0 200 200\" width=\"200\" height=\"200\" class=\"solar-avatar planet-uranus\" role=\"img\" aria-label=\"Uranus base solar avatar\">\n  <title>Uranus Base Avatar</title>\n  <desc>Themeable rotated cat-eared Uranus SVG avatar with vertical ring and without expression features.</desc>\n  <defs>\n    <clipPath id=\"uranus-body-clip\">\n      <path d=\"M 54 121 C 50.2 109, 50.2 91, 54 79 C 50.5 75, 47.6 71.5, 48.2 68.5 C 56 60, 74 45, 102 45 C 129.6 45, 152 69.6, 152 100 C 152 130.4, 129.6 155, 102 155 C 74 155, 56 140, 48.2 131.5 C 47.6 128.5, 50.5 125, 54 121 Z\"/>\n    </clipPath>\n    <style>\n      .planet-uranus .planet-base {\n        fill: #D6E5EC;\n      }\n      .planet-uranus .planet-mist-light {\n        fill: #E7F2F7;\n      }\n      .planet-uranus .planet-mist-cool {\n        fill: #C3D8E3;\n      }\n      .planet-uranus .planet-shadow {\n        fill: #BDCDD8;\n      }\n      .planet-uranus .planet-outline {\n        fill: none;\n        stroke: var(--avatar-ink, #231F1D);\n        stroke-width: var(--avatar-stroke-w, 3.2);\n        stroke-linecap: round;\n        stroke-linejoin: round;\n      }\n      .planet-uranus .planet-tuck {\n        fill: none;\n        stroke: var(--avatar-ink, #231F1D);\n        stroke-width: calc(var(--avatar-stroke-w, 3.2) * 0.72);\n        stroke-linecap: round;\n        stroke-linejoin: round;\n      }\n      .planet-uranus .planet-ring {\n        fill: none;\n        stroke: var(--avatar-ring-ice-stroke, #2C3A45);\n        stroke-linecap: round;\n        stroke-linejoin: round;\n      }\n      .planet-uranus .planet-micro {\n        opacity: var(--avatar-micro-opacity, 1);\n      }\n      .planet-uranus .planet-sparkle {\n        fill: none;\n        stroke: var(--avatar-outer-ink, #231F1D);\n        stroke-width: 2.2;\n        stroke-linecap: round;\n        opacity: var(--avatar-sparkle-opacity, 1);\n      }\n    </style>\n  </defs>\n\n  <g id=\"layer-ring-back\">\n    <g class=\"planet-ring-group planet-ring-back\" data-ring-enabled=\"1\" data-ring-style=\"multi-wire\" data-ring-cx=\"96\" data-ring-cy=\"100\" data-ring-rx=\"73.5\" data-ring-ry=\"12.13\" data-ring-inclination=\"80.5\" data-ring-tilt=\"-82.2\" data-ring-band-width=\"0\" data-ring-stroke-width=\"2.4\" data-ring-stroke-color=\"\" data-ring-fill-color=\"#D8EEF5\" data-ring-opacity=\"1\">\n      <g class=\"planet-micro\">\n        <path class=\"planet-ring planet-ring-ice planet-ring-sub\" fill=\"none\" stroke=\"#2C3A45\" stroke-width=\"1.34\" stroke-opacity=\"0.72\" stroke-linecap=\"round\" stroke-linejoin=\"round\" d=\"M 87.27 163.71 A 64.31 10.61 -82.2 0 1 104.73 36.29\"/>\n        <path class=\"planet-ring planet-ring-ice planet-ring-sub\" fill=\"none\" stroke=\"#2C3A45\" stroke-width=\"0.96\" stroke-opacity=\"0.44\" stroke-linecap=\"round\" stroke-linejoin=\"round\" d=\"M 88.02 158.26 A 58.8 9.7 -82.2 0 1 103.98 41.74\"/>\n      </g>\n      <path class=\"planet-ring planet-ring-ice\" fill=\"none\" stroke=\"#2C3A45\" stroke-width=\"2.4\" stroke-linecap=\"round\" stroke-linejoin=\"round\" d=\"M 86.02 172.82 A 73.5 12.13 -82.2 0 1 105.98 27.18\"/>\n    </g>\n  </g>\n\n  <g id=\"layer-body\">\n    <path class=\"planet-base\" fill=\"#D6E5EC\" stroke=\"none\" d=\"M 54 121 C 50.2 109, 50.2 91, 54 79 C 50.5 75, 47.6 71.5, 48.2 68.5 C 56 60, 74 45, 102 45 C 129.6 45, 152 69.6, 152 100 C 152 130.4, 129.6 155, 102 155 C 74 155, 56 140, 48.2 131.5 C 47.6 128.5, 50.5 125, 54 121 Z\"/>\n  </g>\n\n  <g id=\"layer-surface\" clip-path=\"url(#uranus-body-clip)\">\n    <path class=\"planet-mist-light\" fill=\"#E7F2F7\" stroke=\"none\" d=\"M 42 40 L 82 40 C 84.5 68, 80.5 102, 83.5 132 S 83 154, 82 162 L 42 162 Z\"/>\n    <path class=\"planet-mist-cool\" fill=\"#C3D8E3\" stroke=\"none\" d=\"M 114 40 C 116.4 68, 112.8 102, 115.6 132 S 115.4 154, 114.4 162 L 130.4 162 C 132 134, 128.8 100, 131.4 70 S 131.2 46, 130 40 Z\"/>\n    <path class=\"planet-shadow\" fill=\"#BDCDD8\" stroke=\"none\" d=\"M 140 40 C 142.2 70, 139.2 102, 142 134 S 141.8 154, 140.8 162 L 158 162 L 158 40 Z\"/>\n  </g>\n\n  <g id=\"layer-outline\">\n    <path class=\"planet-outline\" fill=\"none\" stroke=\"#231F1D\" stroke-width=\"3.2\" stroke-linecap=\"round\" stroke-linejoin=\"round\" d=\"M 54 121 C 50.2 109, 50.2 91, 54 79 C 50.5 75, 47.6 71.5, 48.2 68.5 C 56 60, 74 45, 102 45 C 129.6 45, 152 69.6, 152 100 C 152 130.4, 129.6 155, 102 155 C 74 155, 56 140, 48.2 131.5 C 47.6 128.5, 50.5 125, 54 121 Z\"/>\n    <path class=\"planet-tuck\" fill=\"none\" stroke=\"#231F1D\" stroke-width=\"2.3\" stroke-linecap=\"round\" stroke-linejoin=\"round\" d=\"M 54.6 122.8 L 54 121\"/>\n    <path class=\"planet-tuck\" fill=\"none\" stroke=\"#231F1D\" stroke-width=\"2.3\" stroke-linecap=\"round\" stroke-linejoin=\"round\" d=\"M 54 79 L 54.6 77.2\"/>\n  </g>\n\n  <g id=\"layer-ring-front\">\n    <g class=\"planet-ring-group planet-ring-front\" data-ring-enabled=\"1\" data-ring-style=\"multi-wire\" data-ring-cx=\"96\" data-ring-cy=\"100\" data-ring-rx=\"73.5\" data-ring-ry=\"12.13\" data-ring-inclination=\"80.5\" data-ring-tilt=\"-82.2\" data-ring-band-width=\"0\" data-ring-stroke-width=\"2.4\" data-ring-stroke-color=\"\" data-ring-fill-color=\"#D8EEF5\" data-ring-opacity=\"1\">\n      <g class=\"planet-micro\">\n        <path class=\"planet-ring planet-ring-ice planet-ring-sub\" fill=\"none\" stroke=\"#2C3A45\" stroke-width=\"1.34\" stroke-opacity=\"0.72\" stroke-linecap=\"round\" stroke-linejoin=\"round\" d=\"M 104.73 36.29 A 64.31 10.61 -82.2 0 1 87.27 163.71\"/>\n        <path class=\"planet-ring planet-ring-ice planet-ring-sub\" fill=\"none\" stroke=\"#2C3A45\" stroke-width=\"0.96\" stroke-opacity=\"0.44\" stroke-linecap=\"round\" stroke-linejoin=\"round\" d=\"M 103.98 41.74 A 58.8 9.7 -82.2 0 1 88.02 158.26\"/>\n      </g>\n      <path class=\"planet-ring planet-ring-ice\" fill=\"none\" stroke=\"#2C3A45\" stroke-width=\"2.4\" stroke-linecap=\"round\" stroke-linejoin=\"round\" d=\"M 105.98 27.18 A 73.5 12.13 -82.2 0 1 86.02 172.82\"/>\n    </g>\n    <g class=\"orbit-actor permanent-moon planet-micro\" data-orbit-id=\"titania\" data-orbit-cx=\"96\" data-orbit-cy=\"100\" data-orbit-rx=\"90.5\" data-orbit-ry=\"38.25\" data-orbit-inclination=\"65\" data-orbit-tilt=\"-82.2\" data-orbit-ecc=\"0\" data-orbit-speed=\"0.62\" data-orbit-phase=\"2.548\" data-orbit-base-x=\"0\" data-orbit-base-y=\"0\" data-orbit-depth-scale=\"0.22\" transform=\"translate(107.008, 177.237) scale(1.123)\">\n      <circle class=\"uranus-moon-titania\" cx=\"0\" cy=\"0\" r=\"4.8\" fill=\"#CBD5E1\" stroke=\"none\"/>\n      <path class=\"uranus-moon-titania-shade\" fill=\"#94A3B8\" stroke=\"none\" d=\"M 2.80 -3.90 A 4.8 4.8 0 0 1 -3.30 3.50 A 4.4 4.4 0 0 0 2.80 -3.90 Z\"/>\n      <circle class=\"uranus-moon-glint\" cx=\"-1.60\" cy=\"-1.80\" r=\"1.15\" fill=\"#F8FAFC\" stroke=\"none\"/>\n      <circle class=\"uranus-moon-outline\" cx=\"0\" cy=\"0\" r=\"4.8\" fill=\"none\" stroke=\"#231F1D\" stroke-width=\"2.0\"/>\n    </g>\n    <g class=\"orbit-actor permanent-moon planet-micro\" data-orbit-id=\"miranda\" data-orbit-cx=\"96\" data-orbit-cy=\"100\" data-orbit-rx=\"83\" data-orbit-ry=\"24.27\" data-orbit-inclination=\"73\" data-orbit-tilt=\"-82.2\" data-orbit-ecc=\"0\" data-orbit-speed=\"1.48\" data-orbit-phase=\"0.419\" data-orbit-base-x=\"0\" data-orbit-base-y=\"0\" data-orbit-depth-scale=\"0.22\" transform=\"translate(116.071, 26.218) scale(1.089)\">\n      <circle class=\"uranus-moon-miranda\" cx=\"0\" cy=\"0\" r=\"3.5\" fill=\"#E0F2FE\" stroke=\"none\"/>\n      <path class=\"uranus-moon-miranda-shade\" fill=\"#7DD3FC\" stroke=\"none\" d=\"M 2.20 -2.70 A 3.5 3.5 0 0 1 -2.50 2.50 A 3.2 3.2 0 0 0 2.20 -2.70 Z\"/>\n      <path class=\"uranus-moon-miranda-rift\" fill=\"none\" stroke=\"#38BDF8\" stroke-width=\"1.0\" stroke-linecap=\"round\" d=\"M -2.10 -0.90 L 0.70 0.70\"/>\n      <circle class=\"uranus-moon-outline\" cx=\"0\" cy=\"0\" r=\"3.5\" fill=\"none\" stroke=\"#231F1D\" stroke-width=\"1.9\"/>\n    </g>\n  </g>\n\n  <g id=\"face-slot\" data-slot=\"expression\" data-orientation=\"-90\" data-center=\"67,100\" data-safe-box=\"54,74,24,52\"></g>\n\n  <g id=\"layer-accents\">\n    <g class=\"planet-sparkle\" stroke=\"#231F1D\" stroke-width=\"2.2\" stroke-linecap=\"round\" fill=\"none\">\n      <path d=\"M 164.3 35.4 L 163.7 48.6\"/>\n      <path d=\"M 158.4 39.4 L 169.6 44.6\"/>\n      <path d=\"M 158.8 45.2 L 169.2 38.7\"/>\n    </g>\n    <g class=\"planet-sparkle\" stroke=\"#231F1D\" stroke-width=\"2.2\" stroke-linecap=\"round\" fill=\"none\">\n      <path d=\"M 163.8 152.1 L 164.3 163.9\"/>\n      <path d=\"M 158.8 155.5 L 169.2 160.5\"/>\n      <path d=\"M 159.2 160.9 L 168.8 155.0\"/>\n    </g>\n  </g>\n</svg>", "neptune": "<svg xmlns=\"http://www.w3.org/2000/svg\" viewBox=\"0 0 200 200\" width=\"200\" height=\"200\" class=\"solar-avatar planet-neptune\" role=\"img\" aria-label=\"Neptune base solar avatar\">\n  <title>Neptune Base Avatar</title>\n  <desc>Themeable cat-eared Neptune SVG avatar without expression features.</desc>\n  <defs>\n    <clipPath id=\"neptune-body-clip\">\n      <path d=\"M 79 54 C 91 50.2, 109 50.2, 121 54 C 125 50.5, 128.5 47.6, 131.5 48.2 C 140 56, 155 74, 155 102 C 155 129.6, 130.4 152, 100 152 C 69.6 152, 45 129.6, 45 102 C 45 74, 60 56, 68.5 48.2 C 71.5 47.6, 75 50.5, 79 54 Z\"/>\n    </clipPath>\n    <style>\n      .planet-neptune .planet-base {\n        fill: #2E9AD3;\n      }\n      .planet-neptune .planet-band-deep {\n        fill: #0B6FB2;\n      }\n      .planet-neptune .planet-cloud {\n        fill: #EFF7FC;\n      }\n      .planet-neptune .planet-spot {\n        fill: #06558F;\n      }\n      .planet-neptune .planet-shadow {\n        fill: #085C9B;\n      }\n      .planet-neptune .planet-outline {\n        fill: none;\n        stroke: var(--avatar-ink, #231F1D);\n        stroke-width: var(--avatar-stroke-w, 3.2);\n        stroke-linecap: round;\n        stroke-linejoin: round;\n      }\n      .planet-neptune .planet-tuck {\n        fill: none;\n        stroke: var(--avatar-ink, #231F1D);\n        stroke-width: calc(var(--avatar-stroke-w, 3.2) * 0.72);\n        stroke-linecap: round;\n        stroke-linejoin: round;\n      }\n      .planet-neptune .planet-micro {\n        opacity: var(--avatar-micro-opacity, 1);\n      }\n      .planet-neptune .planet-sparkle {\n        fill: none;\n        stroke: var(--avatar-outer-ink, #231F1D);\n        stroke-width: 2.2;\n        stroke-linecap: round;\n        opacity: var(--avatar-sparkle-opacity, 1);\n      }\n    </style>\n  </defs>\n\n  <g id=\"layer-ring-back\">\n    <g class=\"orbit-actor permanent-moon planet-micro\" data-orbit-id=\"triton\" data-orbit-cx=\"100\" data-orbit-cy=\"102\" data-orbit-rx=\"86\" data-orbit-ry=\"39.04\" data-orbit-inclination=\"63\" data-orbit-tilt=\"34\" data-orbit-ecc=\"0\" data-orbit-speed=\"-0.68\" data-orbit-phase=\"-0.663\" data-orbit-base-x=\"0\" data-orbit-base-y=\"0\" data-orbit-depth-scale=\"0.24\" transform=\"translate(169.624, 119.971) scale(0.852)\">\n      <circle class=\"neptune-moon-triton\" cx=\"0\" cy=\"0\" r=\"5.4\" fill=\"#F2D6D0\" stroke=\"none\"/>\n      <path class=\"neptune-moon-triton-cap\" fill=\"#CFFAFE\" stroke=\"none\" d=\"M -4.20 3.40 A 5.4 5.4 0 0 0 4.20 3.40 Q 0.00 1.20, -4.20 3.40 Z\"/>\n      <circle class=\"neptune-moon-triton-plume\" cx=\"2.30\" cy=\"1.70\" r=\"0.9\" fill=\"#38BDF8\" stroke=\"none\"/>\n      <circle class=\"neptune-moon-glint\" cx=\"-1.70\" cy=\"-2.20\" r=\"1.15\" fill=\"#FFFDF8\" stroke=\"none\"/>\n      <circle class=\"neptune-moon-outline\" cx=\"0\" cy=\"0\" r=\"5.4\" fill=\"none\" stroke=\"#231F1D\" stroke-width=\"2.0\"/>\n    </g>\n  </g>\n\n  <g id=\"layer-body\">\n    <path class=\"planet-base\" fill=\"#2E9AD3\" stroke=\"none\" d=\"M 79 54 C 91 50.2, 109 50.2, 121 54 C 125 50.5, 128.5 47.6, 131.5 48.2 C 140 56, 155 74, 155 102 C 155 129.6, 130.4 152, 100 152 C 69.6 152, 45 129.6, 45 102 C 45 74, 60 56, 68.5 48.2 C 71.5 47.6, 75 50.5, 79 54 Z\"/>\n  </g>\n\n  <g id=\"layer-surface\" clip-path=\"url(#neptune-body-clip)\">\n    <path class=\"planet-band-deep\" fill=\"#0B6FB2\" stroke=\"none\" d=\"M 38 42 L 162 42 L 162 64.8 C 138 66.4, 114 64.0, 92 65.4 S 54 66.2, 38 64.6 Z\"/>\n    <path class=\"planet-band-deep\" fill=\"#0B6FB2\" stroke=\"none\" d=\"M 38 69.4 C 62 70.8, 86 68.4, 108 69.8 S 144 70.6, 162 69.2 L 162 73.4 C 138 74.2, 114 72.6, 92 73.6 S 54 74.4, 38 73.2 Z\"/>\n    <path class=\"planet-band-deep\" fill=\"#0B6FB2\" stroke=\"none\" d=\"M 38 128.4 C 62 130.0, 88 127.6, 112 128.8 S 144 129.8, 162 127.6 L 162 158 L 38 158 Z\"/>\n    <path class=\"planet-shadow\" fill=\"#085C9B\" stroke=\"none\" d=\"M 38 142.4 C 62 144.2, 88 141.6, 112 143.0 S 144 143.8, 162 141.8 L 162 158 L 38 158 Z\"/>\n    <path class=\"planet-spot\" fill=\"#06558F\" stroke=\"none\" d=\"M 116 99.0 C 125.4 99.0, 133 103.0, 133 108.0 C 133 113.0, 125.4 117.0, 116 117.0 C 106.6 117.0, 99 113.0, 99 108.0 C 99 103.0, 106.6 99.0, 116 99.0 Z\"/>\n    <path class=\"planet-cloud\" fill=\"#EFF7FC\" stroke=\"none\" d=\"M 109.2 99.6 C 113.8 98.8, 119.2 98.8, 123.8 99.6 C 125.2 99.8, 125.8 100.6, 125.6 101.5 C 125.4 102.3, 124.2 102.7, 122.8 102.5 C 118.8 102.0, 114.2 102.0, 110.2 102.5 C 108.8 102.7, 107.6 102.3, 107.4 101.5 C 107.2 100.6, 107.8 99.8, 109.2 99.6 Z\"/>\n    <path class=\"planet-cloud\" fill=\"#EFF7FC\" stroke=\"none\" d=\"M 102.8 111.4 C 107.6 112.4, 113.2 112.8, 119.5 112.8 C 121.2 112.8, 122.4 113.5, 122.4 114.6 C 122.4 115.9, 119.6 117.0, 116.0 117.0 C 108.8 117.0, 102.4 115.2, 100.4 112.8 C 99.6 111.8, 101.0 111.0, 102.8 111.4 Z\"/>\n    <path class=\"planet-cloud\" fill=\"#EFF7FC\" stroke=\"none\" d=\"M 91.5 119.2 C 114 119.8, 138 118.6, 160 119.2 L 160 123.6 C 138 123.0, 114 124.2, 91.5 123.4 C 89.8 123.4, 88.8 122.5, 88.8 121.3 C 88.8 120.1, 89.8 119.2, 91.5 119.2 Z\"/>\n  </g>\n\n  <g id=\"layer-outline\">\n    <path class=\"planet-outline\" fill=\"none\" stroke=\"#231F1D\" stroke-width=\"3.2\" stroke-linecap=\"round\" stroke-linejoin=\"round\" d=\"M 79 54 C 91 50.2, 109 50.2, 121 54 C 125 50.5, 128.5 47.6, 131.5 48.2 C 140 56, 155 74, 155 102 C 155 129.6, 130.4 152, 100 152 C 69.6 152, 45 129.6, 45 102 C 45 74, 60 56, 68.5 48.2 C 71.5 47.6, 75 50.5, 79 54 Z\"/>\n    <path class=\"planet-tuck\" fill=\"none\" stroke=\"#231F1D\" stroke-width=\"2.3\" stroke-linecap=\"round\" stroke-linejoin=\"round\" d=\"M 77.2 54.6 L 79 54\"/>\n    <path class=\"planet-tuck\" fill=\"none\" stroke=\"#231F1D\" stroke-width=\"2.3\" stroke-linecap=\"round\" stroke-linejoin=\"round\" d=\"M 121 54 L 122.8 54.6\"/>\n  </g>\n\n  <g id=\"layer-ring-front\">\n    <g class=\"orbit-actor permanent-moon planet-micro\" data-orbit-id=\"proteus\" data-orbit-cx=\"100\" data-orbit-cy=\"102\" data-orbit-rx=\"68\" data-orbit-ry=\"18.74\" data-orbit-inclination=\"74\" data-orbit-tilt=\"-14\" data-orbit-ecc=\"0\" data-orbit-speed=\"1.38\" data-orbit-phase=\"2.758\" data-orbit-base-x=\"0\" data-orbit-base-y=\"0\" data-orbit-depth-scale=\"0.2\" transform=\"translate(40.523, 124.065) scale(1.075)\">\n      <circle class=\"neptune-moon-proteus\" cx=\"0\" cy=\"0\" r=\"3.2\" fill=\"#CBD5E1\" stroke=\"none\"/>\n      <path class=\"neptune-moon-proteus-shade\" fill=\"#94A3B8\" stroke=\"none\" d=\"M 2.00 -2.50 A 3.2 3.2 0 0 1 -2.30 2.20 A 2.9 2.9 0 0 0 2.00 -2.50 Z\"/>\n      <circle class=\"neptune-moon-outline\" cx=\"0\" cy=\"0\" r=\"3.2\" fill=\"none\" stroke=\"#231F1D\" stroke-width=\"1.9\"/>\n    </g>\n  </g>\n\n  <g id=\"face-slot\" data-slot=\"expression\" data-center=\"100,87\" data-safe-box=\"68,74,64,26\"></g>\n\n  <g id=\"layer-accents\">\n    <g class=\"planet-sparkle\" stroke=\"#231F1D\" stroke-width=\"2.2\" stroke-linecap=\"round\" fill=\"none\">\n      <path d=\"M 34.3 149.6 L 33.7 162.4\"/>\n      <path d=\"M 28.5 153.4 L 39.5 158.6\"/>\n      <path d=\"M 29.0 159.2 L 39.0 152.8\"/>\n    </g>\n    <g class=\"planet-sparkle\" stroke=\"#231F1D\" stroke-width=\"2.2\" stroke-linecap=\"round\" fill=\"none\">\n      <path d=\"M 165.7 40.0 L 166.3 52.0\"/>\n      <path d=\"M 160.6 43.5 L 171.4 48.5\"/>\n      <path d=\"M 161.1 49.1 L 170.9 42.9\"/>\n    </g>\n  </g>\n</svg>", "pluto": "<svg xmlns=\"http://www.w3.org/2000/svg\" viewBox=\"0 0 200 200\" width=\"200\" height=\"200\" class=\"solar-avatar planet-pluto\" role=\"img\" aria-label=\"Pluto base solar avatar\">\n  <title>Pluto Base Avatar</title>\n  <desc>Themeable cat-eared Pluto SVG avatar without expression features.</desc>\n  <defs>\n    <clipPath id=\"pluto-body-clip\">\n      <path d=\"M 79 54 C 91 50.2, 109 50.2, 121 54 C 125 50.5, 128.5 47.6, 131.5 48.2 C 140 56, 155 74, 155 102 C 155 129.6, 130.4 152, 100 152 C 69.6 152, 45 129.6, 45 102 C 45 74, 60 56, 68.5 48.2 C 71.5 47.6, 75 50.5, 79 54 Z\"/>\n    </clipPath>\n    <style>\n      .planet-pluto .planet-base {\n        fill: #E4CD89;\n      }\n      .planet-pluto .planet-cloud-sage {\n        fill: #C6C6A8;\n      }\n      .planet-pluto .planet-cloud-cream {\n        fill: #EFE0AE;\n      }\n      .planet-pluto .planet-cloud-taupe {\n        fill: #A7A28B;\n      }\n      .planet-pluto .planet-shadow {\n        fill: #9E9984;\n      }\n      .planet-pluto .planet-outline {\n        fill: none;\n        stroke: var(--avatar-ink, #231F1D);\n        stroke-width: var(--avatar-stroke-w, 3.2);\n        stroke-linecap: round;\n        stroke-linejoin: round;\n      }\n      .planet-pluto .planet-tuck {\n        fill: none;\n        stroke: var(--avatar-ink, #231F1D);\n        stroke-width: calc(var(--avatar-stroke-w, 3.2) * 0.72);\n        stroke-linecap: round;\n        stroke-linejoin: round;\n      }\n      .planet-pluto .planet-micro {\n        opacity: var(--avatar-micro-opacity, 1);\n      }\n      .planet-pluto .planet-sparkle {\n        fill: none;\n        stroke: var(--avatar-outer-ink, #231F1D);\n        stroke-width: 2.2;\n        stroke-linecap: round;\n        opacity: var(--avatar-sparkle-opacity, 1);\n      }\n    </style>\n  </defs>\n\n  <g id=\"layer-ring-back\">\n    <g class=\"orbit-actor permanent-moon planet-micro\" data-orbit-id=\"nix\" data-orbit-cx=\"100\" data-orbit-cy=\"102\" data-orbit-rx=\"88\" data-orbit-ry=\"41.31\" data-orbit-inclination=\"62\" data-orbit-tilt=\"14\" data-orbit-ecc=\"0.06\" data-orbit-speed=\"0.44\" data-orbit-phase=\"-0.628\" data-orbit-base-x=\"0\" data-orbit-base-y=\"0\" data-orbit-depth-scale=\"0.16\" transform=\"translate(168.971, 91.856) scale(0.897)\">\n      <circle class=\"pluto-moon-nix\" cx=\"0\" cy=\"0\" r=\"2.9\" fill=\"#F1F5F9\" stroke=\"none\"/>\n      <path class=\"pluto-moon-nix-shade\" fill=\"#CBD5E1\" stroke=\"none\" d=\"M 1.80 -2.20 A 2.9 2.9 0 0 1 -2.10 2.00 A 2.6 2.6 0 0 0 1.80 -2.20 Z\"/>\n      <circle class=\"pluto-moon-outline\" cx=\"0\" cy=\"0\" r=\"2.9\" fill=\"none\" stroke=\"#231F1D\" stroke-width=\"1.8\"/>\n    </g>\n  </g>\n\n  <g id=\"layer-body\">\n    <path class=\"planet-base\" fill=\"#E4CD89\" stroke=\"none\" d=\"M 79 54 C 91 50.2, 109 50.2, 121 54 C 125 50.5, 128.5 47.6, 131.5 48.2 C 140 56, 155 74, 155 102 C 155 129.6, 130.4 152, 100 152 C 69.6 152, 45 129.6, 45 102 C 45 74, 60 56, 68.5 48.2 C 71.5 47.6, 75 50.5, 79 54 Z\"/>\n  </g>\n\n  <g id=\"layer-surface\" clip-path=\"url(#pluto-body-clip)\">\n    <path class=\"planet-cloud-sage\" fill=\"#C6C6A8\" stroke=\"none\" d=\"M 36 42 L 96 42 C 98 56, 86 68, 76 80 S 66 108, 76 126 S 90 150, 82 158 L 36 158 Z\"/>\n    <path class=\"planet-cloud-cream\" fill=\"#EFE0AE\" stroke=\"none\" d=\"M 122 109 C 115 103, 102 105, 102 114 C 102 122, 113 130, 122 130 C 131 130, 142 122, 142 114 C 142 105, 129 103, 122 109 Z\"/>\n    <path class=\"planet-cloud-taupe\" fill=\"#A7A28B\" stroke=\"none\" d=\"M 52 158 L 52 142 C 68 134, 82 128, 98 128 S 126 135, 138 144 L 138 158 Z\"/>\n    <path class=\"planet-shadow\" fill=\"#9E9984\" stroke=\"none\" d=\"M 64 158 L 64 147 C 76 140, 86 136, 98 136 S 118 141, 126 148 L 126 158 Z\"/>\n  </g>\n\n  <g id=\"layer-outline\">\n    <path class=\"planet-outline\" fill=\"none\" stroke=\"#231F1D\" stroke-width=\"3.2\" stroke-linecap=\"round\" stroke-linejoin=\"round\" d=\"M 79 54 C 91 50.2, 109 50.2, 121 54 C 125 50.5, 128.5 47.6, 131.5 48.2 C 140 56, 155 74, 155 102 C 155 129.6, 130.4 152, 100 152 C 69.6 152, 45 129.6, 45 102 C 45 74, 60 56, 68.5 48.2 C 71.5 47.6, 75 50.5, 79 54 Z\"/>\n    <path class=\"planet-tuck\" fill=\"none\" stroke=\"#231F1D\" stroke-width=\"2.3\" stroke-linecap=\"round\" stroke-linejoin=\"round\" d=\"M 77.2 54.6 L 79 54\"/>\n    <path class=\"planet-tuck\" fill=\"none\" stroke=\"#231F1D\" stroke-width=\"2.3\" stroke-linecap=\"round\" stroke-linejoin=\"round\" d=\"M 121 54 L 122.8 54.6\"/>\n  </g>\n\n  <g id=\"layer-ring-front\">\n    <g class=\"orbit-actor permanent-moon planet-micro\" data-orbit-id=\"charon\" data-orbit-cx=\"100\" data-orbit-cy=\"102\" data-orbit-rx=\"70\" data-orbit-ry=\"23.94\" data-orbit-inclination=\"70\" data-orbit-tilt=\"-18\" data-orbit-ecc=\"0\" data-orbit-speed=\"1.08\" data-orbit-phase=\"2.827\" data-orbit-base-x=\"0\" data-orbit-base-y=\"0\" data-orbit-depth-scale=\"0.24\" transform=\"translate(38.971, 129.609) scale(1.074)\">\n      <circle class=\"pluto-moon-charon\" cx=\"0\" cy=\"0\" r=\"6.8\" fill=\"#CBD5E1\" stroke=\"none\"/>\n      <path class=\"pluto-moon-charon-shade\" fill=\"#94A3B8\" stroke=\"none\" d=\"M 4.40 -5.20 A 6.8 6.8 0 0 1 -5.20 4.50 A 6.2 6.2 0 0 0 4.40 -5.20 Z\"/>\n      <path class=\"pluto-moon-charon-cap\" fill=\"#A67C68\" stroke=\"none\" d=\"M -4.60 -5.00 A 6.8 6.8 0 0 1 4.60 -5.00 Q 0.00 -2.70, -4.60 -5.00 Z\"/>\n      <circle class=\"pluto-moon-glint\" cx=\"-2.30\" cy=\"-2.00\" r=\"1.45\" fill=\"#F8FAFC\" stroke=\"none\"/>\n      <circle class=\"pluto-moon-outline\" cx=\"0\" cy=\"0\" r=\"6.8\" fill=\"none\" stroke=\"#231F1D\" stroke-width=\"2.1\"/>\n    </g>\n  </g>\n\n  <g id=\"face-slot\" data-slot=\"expression\" data-center=\"100,90\" data-safe-box=\"68,76,64,26\"></g>\n\n  <g id=\"layer-accents\">\n    <g class=\"planet-sparkle\" stroke=\"#231F1D\" stroke-width=\"2.2\" stroke-linecap=\"round\" fill=\"none\">\n      <path d=\"M 168.3 67.4 L 167.7 80.6\"/>\n      <path d=\"M 162.4 71.4 L 173.6 76.6\"/>\n      <path d=\"M 162.8 77.2 L 173.2 70.7\"/>\n    </g>\n    <g class=\"planet-sparkle\" stroke=\"#231F1D\" stroke-width=\"2.2\" stroke-linecap=\"round\" fill=\"none\">\n      <path d=\"M 29.8 42.1 L 30.3 53.9\"/>\n      <path d=\"M 24.8 45.5 L 35.2 50.5\"/>\n      <path d=\"M 25.2 50.9 L 34.8 45.0\"/>\n    </g>\n  </g>\n</svg>"};

(function (root, factory) {
  'use strict';
  const api = factory();
  if (typeof module === 'object' && module.exports) {
    module.exports = api;
  }
  if (root) {
    root.SolarSharedExpressions = api;
  }
})(typeof globalThis !== 'undefined' ? globalThis : this, function () {
  'use strict';

  const EXPRESSION_ORDER = [
    'happy',
    'thinking',
    'calm',
    'confused',
    'smug',
    'excited',
    'alert',
    'sleep',
    'error',
    'hype',
    'scared',
    'angry',
    'love',
    'focused',
  ];

  const THYCA_STATE_MAP = {
    idle: 'happy',
    waiting: 'calm',
    thinking: 'thinking',
    working: 'smug',
    writing: 'focused',
    done: 'excited',
    confused: 'confused',
    error: 'error',
    mention: 'alert',
    offline: 'sleep',
    group: 'hype',
  };

  const SHARED_EXPRESSIONS = {
    happy: {
      id: 'happy',
      label: 'Happy',
      labelVi: 'Mặc định / Vui',
      thycaStates: ['idle'],
      coreMarkup:
        '<ellipse class="face-blush face-micro" cx="-25.5" cy="4.2" rx="4.2" ry="2.4" fill="#F28B7D" fill-opacity="0.48"/>' +
        '<ellipse class="face-blush face-micro" cx="25.5" cy="4.2" rx="4.2" ry="2.4" fill="#F28B7D" fill-opacity="0.48"/>' +
        '<g class="eye-group eye-left" data-eye-cx="-18" data-eye-cy="-1.5" data-blinkable="true" data-gaze-range="3.0">' +
        '<ellipse class="face-ink" cx="-18" cy="-1.5" rx="4.4" ry="5.5" fill="#231F1D"/>' +
        '<circle class="face-highlight" cx="-19.4" cy="-3.4" r="1.5" fill="#FFFDF8"/>' +
        '</g>' +
        '<g class="eye-group eye-right" data-eye-cx="18" data-eye-cy="-1.5" data-blinkable="true" data-gaze-range="3.0">' +
        '<ellipse class="face-ink" cx="18" cy="-1.5" rx="4.4" ry="5.5" fill="#231F1D"/>' +
        '<circle class="face-highlight" cx="16.6" cy="-3.4" r="1.5" fill="#FFFDF8"/>' +
        '</g>' +
        '<g class="mouth-group" data-mouth-cy="4.0">' +
        '<path class="face-stroke" fill="none" stroke="#231F1D" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round" d="M -7.5 1.8 C -6.8 6.4, -1.4 6.6, 0 2.5 C 1.4 6.6, 6.8 6.4, 7.5 1.8"/>' +
        '</g>',
      badgeMarkup: '',
    },
    thinking: {
      id: 'thinking',
      label: 'Thinking',
      labelVi: 'Thông minh / Phân tích',
      thycaStates: ['thinking'],
      coreMarkup:
        '<path class="face-glasses-lens" fill="#FFFDF8" fill-opacity="0.34" stroke="none" d="M -24.2 -10.5 L -10.8 -10.5 C -8.7 -10.5, -7.0 -8.8, -7.0 -6.7 L -7.0 2.7 C -7.0 4.8, -8.7 6.5, -10.8 6.5 L -24.2 6.5 C -26.3 6.5, -28.0 4.8, -28.0 2.7 L -28.0 -6.7 C -28.0 -8.8, -26.3 -10.5, -24.2 -10.5 Z"/>' +
        '<path class="face-glasses-lens" fill="#FFFDF8" fill-opacity="0.34" stroke="none" d="M 10.8 -10.5 L 24.2 -10.5 C 26.3 -10.5, 28.0 -8.8, 28.0 -6.7 L 28.0 2.7 C 28.0 4.8, 26.3 6.5, 24.2 6.5 L 10.8 6.5 C 8.7 6.5, 7.0 4.8, 7.0 2.7 L 7.0 -6.7 C 7.0 -8.8, 8.7 -10.5, 10.8 -10.5 Z"/>' +
        '<path class="face-glasses-glint face-micro" fill="none" stroke="#FFFDF8" stroke-opacity="0.78" stroke-width="1.8" stroke-linecap="round" d="M -24.2 -7.2 L -19.8 -2.6"/>' +
        '<path class="face-glasses-glint face-micro" fill="none" stroke="#FFFDF8" stroke-opacity="0.78" stroke-width="1.8" stroke-linecap="round" d="M 10.8 -7.2 L 15.2 -2.6"/>' +
        '<g class="eye-group eye-left" data-eye-cx="-16.2" data-eye-cy="-2.4" data-blinkable="true" data-gaze-range="2.4">' +
        '<circle class="face-ink" cx="-16.2" cy="-2.4" r="3.4" fill="#231F1D"/>' +
        '<circle class="face-highlight" cx="-17.3" cy="-3.6" r="1.15" fill="#FFFDF8"/>' +
        '</g>' +
        '<g class="eye-group eye-right" data-eye-cx="18.8" data-eye-cy="-2.4" data-blinkable="true" data-gaze-range="2.4">' +
        '<circle class="face-ink" cx="18.8" cy="-2.4" r="3.4" fill="#231F1D"/>' +
        '<circle class="face-highlight" cx="17.7" cy="-3.6" r="1.15" fill="#FFFDF8"/>' +
        '</g>' +
        '<path class="face-glasses-outline" fill="none" stroke="#231F1D" stroke-width="4.4" stroke-linecap="round" stroke-linejoin="round" d="M -24.2 -10.5 L -10.8 -10.5 C -8.7 -10.5, -7.0 -8.8, -7.0 -6.7 L -7.0 2.7 C -7.0 4.8, -8.7 6.5, -10.8 6.5 L -24.2 6.5 C -26.3 6.5, -28.0 4.8, -28.0 2.7 L -28.0 -6.7 C -28.0 -8.8, -26.3 -10.5, -24.2 -10.5 Z"/>' +
        '<path class="face-glasses-outline" fill="none" stroke="#231F1D" stroke-width="4.4" stroke-linecap="round" stroke-linejoin="round" d="M 10.8 -10.5 L 24.2 -10.5 C 26.3 -10.5, 28.0 -8.8, 28.0 -6.7 L 28.0 2.7 C 28.0 4.8, 26.3 6.5, 24.2 6.5 L 10.8 6.5 C 8.7 6.5, 7.0 4.8, 7.0 2.7 L 7.0 -6.7 C 7.0 -8.8, 8.7 -10.5, 10.8 -10.5 Z"/>' +
        '<path class="face-glasses-outline" fill="none" stroke="#231F1D" stroke-width="4.2" stroke-linecap="round" d="M -7.0 -2.6 Q 0 -4.8, 7.0 -2.6"/>' +
        '<path class="face-glasses-gold" fill="none" stroke="#F4B93B" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round" d="M -24.2 -10.5 L -10.8 -10.5 C -8.7 -10.5, -7.0 -8.8, -7.0 -6.7 L -7.0 2.7 C -7.0 4.8, -8.7 6.5, -10.8 6.5 L -24.2 6.5 C -26.3 6.5, -28.0 4.8, -28.0 2.7 L -28.0 -6.7 C -28.0 -8.8, -26.3 -10.5, -24.2 -10.5 Z"/>' +
        '<path class="face-glasses-gold" fill="none" stroke="#F4B93B" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round" d="M 10.8 -10.5 L 24.2 -10.5 C 26.3 -10.5, 28.0 -8.8, 28.0 -6.7 L 28.0 2.7 C 28.0 4.8, 26.3 6.5, 24.2 6.5 L 10.8 6.5 C 8.7 6.5, 7.0 4.8, 7.0 2.7 L 7.0 -6.7 C 7.0 -8.8, 8.7 -10.5, 10.8 -10.5 Z"/>' +
        '<path class="face-glasses-gold" fill="none" stroke="#F4B93B" stroke-width="2.0" stroke-linecap="round" d="M -7.0 -2.6 Q 0 -4.8, 7.0 -2.6"/>' +
        '<g class="mouth-group" data-mouth-cy="9.5">' +
        '<path class="face-stroke" fill="none" stroke="#231F1D" stroke-width="2.5" stroke-linecap="round" d="M -3.5 10.2 Q 2.2 11.0, 7.4 8.0"/>' +
        '</g>',
      badgeMarkup: '',
    },
    calm: {
      id: 'calm',
      label: 'Calm',
      labelVi: 'Bình tĩnh / Đơ',
      thycaStates: ['waiting'],
      coreMarkup:
        '<g class="eye-group eye-left" data-eye-cx="-18" data-eye-cy="-1.8" data-blinkable="true" data-gaze-range="3.0">' +
        '<ellipse class="face-ink" cx="-18" cy="-1.8" rx="4.3" ry="5.4" fill="#231F1D"/>' +
        '<circle class="face-highlight" cx="-18" cy="-4.0" r="1.25" fill="#FFFDF8"/>' +
        '</g>' +
        '<g class="eye-group eye-right" data-eye-cx="18" data-eye-cy="-1.8" data-blinkable="true" data-gaze-range="3.0">' +
        '<ellipse class="face-ink" cx="18" cy="-1.8" rx="4.3" ry="5.4" fill="#231F1D"/>' +
        '<circle class="face-highlight" cx="18" cy="-4.0" r="1.25" fill="#FFFDF8"/>' +
        '</g>' +
        '<g class="mouth-group" data-mouth-cy="4.8">' +
        '<path class="face-stroke" fill="none" stroke="#231F1D" stroke-width="2.6" stroke-linecap="round" d="M -7.8 5.2 C -2.2 5.4, 3.2 5.4, 8.6 3.0"/>' +
        '</g>',
      badgeMarkup: '',
    },
    confused: {
      id: 'confused',
      label: 'Confused',
      labelVi: 'Bối rối',
      thycaStates: ['confused'],
      coreMarkup:
        '<path class="face-detail-stroke" fill="none" stroke="#231F1D" stroke-width="2.0" stroke-linecap="round" d="M -24.2 -9.4 Q -19.5 -11.4, -14.8 -8.8"/>' +
        '<path class="face-detail-stroke" fill="none" stroke="#231F1D" stroke-width="2.0" stroke-linecap="round" d="M 9.4 -7.4 Q 14.0 -9.4, 18.6 -7.6"/>' +
        '<g class="eye-group eye-left" data-eye-cx="-19.5" data-eye-cy="-2.8" data-blinkable="true" data-gaze-range="2.6">' +
        '<ellipse class="face-ink" cx="-19.5" cy="-2.8" rx="4.0" ry="4.4" fill="#231F1D"/>' +
        '<circle class="face-highlight" cx="-20.7" cy="-4.0" r="1.15" fill="#FFFDF8"/>' +
        '</g>' +
        '<g class="eye-group eye-right" data-eye-cx="13.8" data-eye-cy="-1.4" data-blinkable="true" data-gaze-range="2.6">' +
        '<ellipse class="face-ink" cx="13.8" cy="-1.4" rx="3.2" ry="3.6" fill="#231F1D"/>' +
        '<circle class="face-highlight" cx="12.7" cy="-2.5" r="1.0" fill="#FFFDF8"/>' +
        '</g>' +
        '<g class="mouth-group" data-mouth-cy="5.4">' +
        '<path class="face-stroke" fill="none" stroke="#231F1D" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round" d="M -10.5 5.4 C -8.5 2.0, -5.5 2.0, -3.5 5.4 S 1.5 8.8, 3.5 5.4 S 8.5 2.0, 10.5 5.4"/>' +
        '</g>' +
        '<g class="face-sweat-group">' +
        '<path class="face-sweat" fill="#8AD4FA" stroke="#231F1D" stroke-width="2.0" stroke-linecap="round" stroke-linejoin="round" d="M 28.0 -12.6 C 26.4 -9.4, 24.6 -7.2, 24.6 -5.2 C 24.6 -3.2, 26.1 -1.8, 28.0 -1.8 C 29.9 -1.8, 31.4 -3.2, 31.4 -5.2 C 31.4 -7.2, 29.6 -9.4, 28.0 -12.6 Z"/>' +
        '<circle class="face-highlight face-micro" cx="26.8" cy="-5.4" r="0.95" fill="#FFFDF8"/>' +
        '</g>',
      badgeMarkup: '',
    },
    smug: {
      id: 'smug',
      label: 'Smug',
      labelVi: 'Tinh nghịch / Tự tin',
      thycaStates: ['working'],
      coreMarkup:
        '<g class="eye-group eye-left" data-eye-cx="-18" data-eye-cy="-0.5" data-blinkable="true" data-gaze-range="2.4">' +
        '<path class="face-ink" fill="#231F1D" stroke="none" d="M -23.0 -3.6 L -12.4 -1.6 C -12.6 2.8, -15.2 5.0, -18.2 4.6 C -21.2 4.2, -23.2 1.2, -23.0 -3.6 Z"/>' +
        '<path class="face-stroke" fill="none" stroke="#231F1D" stroke-width="2.7" stroke-linecap="round" d="M -24.5 -3.9 L -11.4 -1.4"/>' +
        '<circle class="face-highlight" cx="-19.2" cy="0.2" r="1.3" fill="#FFFDF8"/>' +
        '</g>' +
        '<g class="eye-group eye-right" data-eye-cx="18" data-eye-cy="-0.5" data-blinkable="true" data-gaze-range="2.4">' +
        '<path class="face-ink" fill="#231F1D" stroke="none" d="M 12.4 -1.6 L 23.0 -3.6 C 23.2 1.2, 21.2 4.2, 18.2 4.6 C 15.2 5.0, 12.6 2.8, 12.4 -1.6 Z"/>' +
        '<path class="face-stroke" fill="none" stroke="#231F1D" stroke-width="2.7" stroke-linecap="round" d="M 11.4 -1.4 L 24.5 -3.9"/>' +
        '<circle class="face-highlight" cx="16.4" cy="0.2" r="1.3" fill="#FFFDF8"/>' +
        '</g>' +
        '<g class="mouth-group" data-mouth-cy="6.2">' +
        '<path class="face-teeth" fill="#FFFDF8" stroke="#231F1D" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round" d="M -8.8 5.2 C -2.8 6.4, 3.8 5.6, 10.6 1.8 C 9.4 7.8, 3.8 10.6, -1.8 10.2 C -5.8 9.9, -8.2 7.8, -8.8 5.2 Z"/>' +
        '<path class="face-detail-stroke face-micro" fill="none" stroke="#231F1D" stroke-width="1.6" stroke-linecap="round" d="M 1.5 5.4 L 2.2 9.8"/>' +
        '</g>',
      badgeMarkup: '',
    },
    excited: {
      id: 'excited',
      label: 'Excited',
      labelVi: 'Phấn khích / Xong việc',
      thycaStates: ['done'],
      coreMarkup:
        '<ellipse class="face-blush face-micro" cx="-25.2" cy="4.4" rx="4.2" ry="2.4" fill="#F28B7D" fill-opacity="0.52"/>' +
        '<ellipse class="face-blush face-micro" cx="25.2" cy="4.4" rx="4.2" ry="2.4" fill="#F28B7D" fill-opacity="0.52"/>' +
        '<g class="eye-group eye-left" data-eye-cx="-18.5" data-eye-cy="-2.2" data-blinkable="true" data-gaze-range="2.6">' +
        '<ellipse class="face-ink" cx="-18.5" cy="-2.2" rx="4.8" ry="6.0" fill="#231F1D"/>' +
        '<circle class="face-highlight" cx="-20.0" cy="-4.4" r="2.0" fill="#FFFDF8"/>' +
        '<circle class="face-highlight" cx="-16.4" cy="0.6" r="1.05" fill="#FFFDF8"/>' +
        '</g>' +
        '<g class="eye-group eye-right" data-eye-cx="18.5" data-eye-cy="-2.2" data-blinkable="true" data-gaze-range="2.6">' +
        '<ellipse class="face-ink" cx="18.5" cy="-2.2" rx="4.8" ry="6.0" fill="#231F1D"/>' +
        '<circle class="face-highlight" cx="17.0" cy="-4.4" r="2.0" fill="#FFFDF8"/>' +
        '<circle class="face-highlight" cx="20.6" cy="0.6" r="1.05" fill="#FFFDF8"/>' +
        '</g>' +
        '<g class="mouth-group" data-mouth-cy="6.0">' +
        '<path class="face-mouth-interior" fill="#3A1F1D" stroke="none" d="M -9.2 1.6 C -3.0 0.9, 3.0 0.9, 9.2 1.6 C 9.2 8.4, 5.2 11.4, 0 11.4 C -5.2 11.4, -9.2 8.4, -9.2 1.6 Z"/>' +
        '<path class="face-tongue" fill="#F27B72" stroke="none" d="M -5.4 8.2 C -3.4 5.8, 3.4 5.8, 5.4 8.2 C 3.8 10.0, 2.0 10.6, 0 10.6 C -2.0 10.6, -3.8 10.0, -5.4 8.2 Z"/>' +
        '<path class="face-stroke" fill="none" stroke="#231F1D" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round" d="M -9.2 1.6 C -3.0 0.9, 3.0 0.9, 9.2 1.6 C 9.2 8.4, 5.2 11.4, 0 11.4 C -5.2 11.4, -9.2 8.4, -9.2 1.6 Z"/>' +
        '</g>' +
        '<g class="face-sparks">' +
        '<path class="face-detail-stroke" fill="none" stroke="#231F1D" stroke-width="2.1" stroke-linecap="round" d="M -25.5 -8.2 L -30.2 -12.2"/>' +
        '<path class="face-detail-stroke" fill="none" stroke="#231F1D" stroke-width="2.1" stroke-linecap="round" d="M -28.2 -4.0 L -32.6 -5.2"/>' +
        '<path class="face-detail-stroke" fill="none" stroke="#231F1D" stroke-width="2.1" stroke-linecap="round" d="M 25.5 -8.2 L 30.2 -12.2"/>' +
        '<path class="face-detail-stroke" fill="none" stroke="#231F1D" stroke-width="2.1" stroke-linecap="round" d="M 28.2 -4.0 L 32.6 -5.2"/>' +
        '</g>',
      badgeMarkup: '',
    },
    alert: {
      id: 'alert',
      label: 'Alert',
      labelVi: 'Ngạc nhiên / Cảnh báo',
      thycaStates: ['mention'],
      coreMarkup:
        '<circle class="face-sclera" cx="-18.0" cy="-2.0" r="6.4" fill="#FFFDF8" stroke="#231F1D" stroke-width="2.4"/>' +
        '<g class="eye-group eye-left" data-eye-cx="-18" data-eye-cy="-2" data-blinkable="false" data-gaze-range="2.8">' +
        '<circle class="face-ink" cx="-18.0" cy="-2.0" r="2.2" fill="#231F1D"/>' +
        '</g>' +
        '<circle class="face-sclera" cx="18.0" cy="-2.0" r="6.4" fill="#FFFDF8" stroke="#231F1D" stroke-width="2.4"/>' +
        '<g class="eye-group eye-right" data-eye-cx="18" data-eye-cy="-2" data-blinkable="false" data-gaze-range="2.8">' +
        '<circle class="face-ink" cx="18.0" cy="-2.0" r="2.2" fill="#231F1D"/>' +
        '</g>' +
        '<g class="mouth-group" data-mouth-cy="5.8">' +
        '<ellipse class="face-mouth-o" cx="0" cy="5.8" rx="3.8" ry="4.5" fill="#3A1F1D" stroke="#231F1D" stroke-width="2.4"/>' +
        '</g>',
      badgeMarkup:
        '<g class="badge-motion">' +
        '<path class="face-badge-stroke" fill="none" stroke="#231F1D" stroke-width="4.3" stroke-linecap="round" d="M 1.2 -10.5 Q 0.4 -5.0, -0.4 0.6"/>' +
        '<circle class="face-badge-fill" cx="-1.0" cy="6.6" r="2.6" fill="#231F1D"/>' +
        '</g>',
    },
    sleep: {
      id: 'sleep',
      label: 'Sleep',
      labelVi: 'Ngủ / Nghỉ ngơi',
      thycaStates: ['offline'],
      coreMarkup:
        '<ellipse class="face-blush face-micro" cx="-25.5" cy="4.0" rx="4.0" ry="2.2" fill="#F28B7D" fill-opacity="0.45"/>' +
        '<ellipse class="face-blush face-micro" cx="25.5" cy="4.0" rx="4.0" ry="2.2" fill="#F28B7D" fill-opacity="0.45"/>' +
        '<g class="eye-group eye-left" data-eye-cx="-18" data-eye-cy="-1" data-blinkable="false" data-gaze-range="0">' +
        '<path class="face-stroke" fill="none" stroke="#231F1D" stroke-width="2.6" stroke-linecap="round" d="M -23.5 -2.4 C -21.6 2.8, -14.4 2.8, -12.5 -2.4"/>' +
        '</g>' +
        '<g class="eye-group eye-right" data-eye-cx="18" data-eye-cy="-1" data-blinkable="false" data-gaze-range="0">' +
        '<path class="face-stroke" fill="none" stroke="#231F1D" stroke-width="2.6" stroke-linecap="round" d="M 12.5 -2.4 C 14.4 2.8, 21.6 2.8, 23.5 -2.4"/>' +
        '</g>' +
        '<g class="mouth-group" data-mouth-cy="6.0">' +
        '<path class="face-stroke" fill="none" stroke="#231F1D" stroke-width="2.4" stroke-linecap="round" d="M -4.2 5.4 Q 0 7.4, 4.2 5.4"/>' +
        '</g>',
      badgeMarkup:
        '<g class="badge-motion">' +
        '<path class="face-badge-stroke" fill="none" stroke="#231F1D" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round" d="M -9.2 3.2 L -4.4 3.2 L -9.0 8.2 L -4.0 8.2"/>' +
        '<path class="face-badge-stroke" fill="none" stroke="#231F1D" stroke-width="3.2" stroke-linecap="round" stroke-linejoin="round" d="M -3.0 -4.8 L 3.8 -4.8 L -2.8 2.4 L 4.0 2.4"/>' +
        '<path class="face-badge-stroke face-micro" fill="none" stroke="#231F1D" stroke-width="2.0" stroke-linecap="round" stroke-linejoin="round" d="M 5.6 -10.8 L 10.2 -10.8 L 5.8 -6.0 L 10.4 -6.0"/>' +
        '</g>',
    },
    error: {
      id: 'error',
      label: 'Error',
      labelVi: 'Báo lỗi / Xỉu ngang',
      thycaStates: ['error'],
      coreMarkup:
        '<g class="eye-group eye-left" data-eye-cx="-18" data-eye-cy="-2" data-blinkable="false" data-gaze-range="0">' +
        '<path class="face-stroke" fill="none" stroke="#231F1D" stroke-width="2.9" stroke-linecap="round" d="M -22.2 -6.2 L -13.8 2.2"/>' +
        '<path class="face-stroke" fill="none" stroke="#231F1D" stroke-width="2.9" stroke-linecap="round" d="M -13.8 -6.2 L -22.2 2.2"/>' +
        '</g>' +
        '<g class="eye-group eye-right" data-eye-cx="18" data-eye-cy="-2" data-blinkable="false" data-gaze-range="0">' +
        '<path class="face-stroke" fill="none" stroke="#231F1D" stroke-width="2.9" stroke-linecap="round" d="M 13.8 -6.2 L 22.2 2.2"/>' +
        '<path class="face-stroke" fill="none" stroke="#231F1D" stroke-width="2.9" stroke-linecap="round" d="M 22.2 -6.2 L 13.8 2.2"/>' +
        '</g>' +
        '<g class="mouth-group" data-mouth-cy="6.2">' +
        '<path class="face-tongue" fill="#F27B72" stroke="#231F1D" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" d="M 1.0 4.6 C 1.0 10.8, 8.2 10.8, 8.2 4.6"/>' +
        '<path class="face-detail-stroke face-micro" fill="none" stroke="#231F1D" stroke-width="1.4" stroke-linecap="round" d="M 4.6 5.2 L 4.6 8.0"/>' +
        '<path class="face-stroke" fill="none" stroke="#231F1D" stroke-width="2.6" stroke-linecap="round" d="M -8.2 5.6 Q 0 3.2, 8.8 5.2"/>' +
        '</g>',
      badgeMarkup: '',
    },
    hype: {
      id: 'hype',
      label: 'Hype',
      labelVi: 'Hăng say / Họp nhóm',
      thycaStates: ['group'],
      coreMarkup:
        '<ellipse class="face-blush face-micro" cx="-25.5" cy="4.8" rx="4.2" ry="2.3" fill="#F28B7D" fill-opacity="0.52"/>' +
        '<ellipse class="face-blush face-micro" cx="25.5" cy="4.8" rx="4.2" ry="2.3" fill="#F28B7D" fill-opacity="0.52"/>' +
        '<g class="eye-group eye-left" data-eye-cx="-18.2" data-eye-cy="-1.8" data-blinkable="false" data-gaze-range="2.0">' +
        '<path class="face-stroke" fill="none" stroke="#231F1D" stroke-width="2.8" stroke-linecap="round" stroke-linejoin="round" d="M -22.8 -6.6 L -13.6 -1.8 L -22.8 3.0"/>' +
        '</g>' +
        '<g class="eye-group eye-right" data-eye-cx="18.2" data-eye-cy="-1.8" data-blinkable="false" data-gaze-range="2.0">' +
        '<path class="face-stroke" fill="none" stroke="#231F1D" stroke-width="2.8" stroke-linecap="round" stroke-linejoin="round" d="M 22.8 -6.6 L 13.6 -1.8 L 22.8 3.0"/>' +
        '</g>' +
        '<g class="mouth-group" data-mouth-cy="4.4">' +
        '<path class="face-tongue" fill="#F27B72" stroke="#231F1D" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round" d="M -6.2 4.8 L 0 -0.4 L 6.2 4.8 C 3.8 8.8, -3.8 8.8, -6.2 4.8 Z"/>' +
        '</g>',
      badgeMarkup: '',
    },
    scared: {
      id: 'scared',
      label: 'Scared',
      labelVi: 'Run sợ / Tái mặt',
      thycaStates: [],
      coreMarkup:
        '<path class="face-detail-stroke" fill="none" stroke="#231F1D" stroke-width="2.1" stroke-linecap="round" d="M -24.4 -9.6 Q -18.8 -10.8, -13.2 -12.6"/>' +
        '<path class="face-detail-stroke" fill="none" stroke="#231F1D" stroke-width="2.1" stroke-linecap="round" d="M 13.2 -12.6 Q 18.8 -10.8, 24.4 -9.6"/>' +
        '<circle class="face-sclera" cx="-18.2" cy="-2.0" r="6.2" fill="#FFFDF8" stroke="#231F1D" stroke-width="2.4"/>' +
        '<g class="eye-group eye-left" data-eye-cx="-18.2" data-eye-cy="-2.0" data-blinkable="false" data-gaze-range="2.0">' +
        '<circle class="face-ink" cx="-18.2" cy="-2.0" r="1.9" fill="#231F1D"/>' +
        '<circle class="face-highlight face-micro" cx="-18.9" cy="-2.7" r="0.65" fill="#FFFDF8"/>' +
        '</g>' +
        '<circle class="face-sclera" cx="18.2" cy="-2.0" r="6.2" fill="#FFFDF8" stroke="#231F1D" stroke-width="2.4"/>' +
        '<g class="eye-group eye-right" data-eye-cx="18.2" data-eye-cy="-2.0" data-blinkable="false" data-gaze-range="2.0">' +
        '<circle class="face-ink" cx="18.2" cy="-2.0" r="1.9" fill="#231F1D"/>' +
        '<circle class="face-highlight face-micro" cx="17.5" cy="-2.7" r="0.65" fill="#FFFDF8"/>' +
        '</g>' +
        '<g class="face-sweat-group face-micro">' +
        '<path class="face-sweat" fill="#8AD4FA" stroke="#231F1D" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" d="M 28.4 -12.2 C 27.0 -9.6, 25.6 -7.6, 25.6 -6.0 C 25.6 -4.4, 26.8 -3.2, 28.4 -3.2 C 30.0 -3.2, 31.2 -4.4, 31.2 -6.0 C 31.2 -7.6, 29.8 -9.6, 28.4 -12.2 Z"/>' +
        '</g>' +
        '<g class="mouth-group" data-mouth-cy="7.2">' +
        '<path class="face-stroke" fill="none" stroke="#231F1D" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round" d="M -9.2 7.2 C -7.4 4.2, -5.2 4.2, -3.4 7.2 S 0.8 10.2, 2.8 7.2 S 7.2 4.2, 9.2 7.2"/>' +
        '</g>',
      badgeMarkup: '',
    },
    angry: {
      id: 'angry',
      label: 'Angry',
      labelVi: 'Bực / Phồng má dỗi',
      thycaStates: [],
      coreMarkup:
        '<ellipse class="face-blush face-micro" cx="-25.5" cy="4.6" rx="4.6" ry="2.6" fill="#F26B5E" fill-opacity="0.62"/>' +
        '<ellipse class="face-blush face-micro" cx="25.5" cy="4.6" rx="4.6" ry="2.6" fill="#F26B5E" fill-opacity="0.62"/>' +
        '<path class="face-detail-stroke face-micro" fill="none" stroke="#231F1D" stroke-width="1.8" stroke-linecap="round" d="M -26.4 3.4 C -29.2 4.8, -28.8 8.0, -24.8 8.8"/>' +
        '<path class="face-detail-stroke face-micro" fill="none" stroke="#231F1D" stroke-width="1.8" stroke-linecap="round" d="M 26.4 3.4 C 29.2 4.8, 28.8 8.0, 24.8 8.8"/>' +
        '<path class="face-stroke" fill="none" stroke="#231F1D" stroke-width="2.6" stroke-linecap="round" d="M -24.6 -9.6 L -12.4 -5.4"/>' +
        '<path class="face-stroke" fill="none" stroke="#231F1D" stroke-width="2.6" stroke-linecap="round" d="M 24.6 -9.6 L 12.4 -5.4"/>' +
        '<g class="eye-group eye-left" data-eye-cx="-18.0" data-eye-cy="-0.4" data-blinkable="true" data-gaze-range="1.8">' +
        '<path class="face-ink" fill="#231F1D" stroke="none" d="M -22.8 -5.0 L -13.0 -2.4 C -13.2 2.4, -15.6 4.4, -18.2 4.2 C -21.0 4.0, -23.0 1.4, -22.8 -5.0 Z"/>' +
        '<circle class="face-highlight" cx="-19.2" cy="-0.4" r="1.3" fill="#FFFDF8"/>' +
        '</g>' +
        '<g class="eye-group eye-right" data-eye-cx="18.0" data-eye-cy="-0.4" data-blinkable="true" data-gaze-range="1.8">' +
        '<path class="face-ink" fill="#231F1D" stroke="none" d="M 13.0 -2.4 L 22.8 -5.0 C 23.0 1.4, 21.0 4.0, 18.2 4.2 C 15.6 4.4, 13.2 2.4, 13.0 -2.4 Z"/>' +
        '<circle class="face-highlight" cx="16.8" cy="-0.4" r="1.3" fill="#FFFDF8"/>' +
        '</g>' +
        '<g class="mouth-group" data-mouth-cy="6.2">' +
        '<path class="face-stroke" fill="none" stroke="#231F1D" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round" d="M -6.8 7.4 C -5.2 3.2, -1.4 3.2, 0 6.0 C 1.4 3.2, 5.2 3.2, 6.8 7.4"/>' +
        '</g>',
      badgeMarkup:
        '<g class="badge-motion">' +
        '<path class="face-anger-vein" fill="none" stroke="#EF4444" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round" d="M -6.5 -2.2 Q -2.2 -2.2, -2.2 -6.5"/>' +
        '<path class="face-anger-vein" fill="none" stroke="#EF4444" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round" d="M 6.5 -2.2 Q 2.2 -2.2, 2.2 -6.5"/>' +
        '<path class="face-anger-vein" fill="none" stroke="#EF4444" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round" d="M -6.5 2.2 Q -2.2 2.2, -2.2 6.5"/>' +
        '<path class="face-anger-vein" fill="none" stroke="#EF4444" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round" d="M 6.5 2.2 Q 2.2 2.2, 2.2 6.5"/>' +
        '</g>',
    },
    love: {
      id: 'love',
      label: 'Love',
      labelVi: 'Yêu thích / Mắt tim',
      thycaStates: [],
      coreMarkup:
        '<ellipse class="face-blush face-micro" cx="-25.8" cy="4.8" rx="4.8" ry="2.6" fill="#F472B6" fill-opacity="0.62"/>' +
        '<ellipse class="face-blush face-micro" cx="25.8" cy="4.8" rx="4.8" ry="2.6" fill="#F472B6" fill-opacity="0.62"/>' +
        '<g class="eye-group eye-left" data-eye-cx="-18.0" data-eye-cy="-2.0" data-blinkable="true" data-gaze-range="2.2">' +
        '<path class="face-heart-eye" fill="#F472B6" stroke="#231F1D" stroke-width="2.0" stroke-linecap="round" stroke-linejoin="round" d="M -18.0 -5.2 C -19.6 -8.0, -23.8 -7.4, -23.8 -3.4 C -23.8 0.0, -20.6 2.2, -18.0 3.8 C -15.4 2.2, -12.2 0.0, -12.2 -3.4 C -12.2 -7.4, -16.4 -8.0, -18.0 -5.2 Z"/>' +
        '<circle class="face-highlight" cx="-20.4" cy="-4.0" r="1.25" fill="#FFFDF8"/>' +
        '</g>' +
        '<g class="eye-group eye-right" data-eye-cx="18.0" data-eye-cy="-2.0" data-blinkable="true" data-gaze-range="2.2">' +
        '<path class="face-heart-eye" fill="#F472B6" stroke="#231F1D" stroke-width="2.0" stroke-linecap="round" stroke-linejoin="round" d="M 18.0 -5.2 C 16.4 -8.0, 12.2 -7.4, 12.2 -3.4 C 12.2 0.0, 15.4 2.2, 18.0 3.8 C 20.6 2.2, 23.8 0.0, 23.8 -3.4 C 23.8 -7.4, 19.6 -8.0, 18.0 -5.2 Z"/>' +
        '<circle class="face-highlight" cx="15.6" cy="-4.0" r="1.25" fill="#FFFDF8"/>' +
        '</g>' +
        '<g class="mouth-group" data-mouth-cy="4.4">' +
        '<path class="face-stroke" fill="none" stroke="#231F1D" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round" d="M -8.4 1.8 C -7.0 7.2, -1.4 7.2, 0 2.6 C 1.4 7.2, 7.0 7.2, 8.4 1.8"/>' +
        '</g>',
      badgeMarkup: '',
    },
    focused: {
      id: 'focused',
      label: 'Focused',
      labelVi: 'Tập trung / Đang viết',
      thycaStates: ['writing'],
      coreMarkup:
        '<ellipse class="face-blush face-micro" cx="-25.2" cy="4.6" rx="3.8" ry="2.0" fill="#F28B7D" fill-opacity="0.34"/>' +
        '<ellipse class="face-blush face-micro" cx="25.2" cy="4.6" rx="3.8" ry="2.0" fill="#F28B7D" fill-opacity="0.34"/>' +
        '<path class="face-detail-stroke" fill="none" stroke="#231F1D" stroke-width="2.2" stroke-linecap="round" d="M -23.8 -8.2 Q -18.0 -8.8, -12.4 -7.4"/>' +
        '<path class="face-detail-stroke" fill="none" stroke="#231F1D" stroke-width="2.2" stroke-linecap="round" d="M 12.4 -7.4 Q 18.0 -8.8, 23.8 -8.2"/>' +
        '<g class="eye-group eye-left" data-eye-cx="-18.0" data-eye-cy="-1.4" data-blinkable="true" data-gaze-range="2.6">' +
        '<ellipse class="face-ink" cx="-18.0" cy="-1.2" rx="4.3" ry="4.4" fill="#231F1D"/>' +
        '<path class="face-stroke" fill="none" stroke="#231F1D" stroke-width="2.4" stroke-linecap="round" d="M -23.2 -4.8 L -12.8 -4.4"/>' +
        '<circle class="face-highlight" cx="-19.2" cy="-2.4" r="1.35" fill="#FFFDF8"/>' +
        '</g>' +
        '<g class="eye-group eye-right" data-eye-cx="18.0" data-eye-cy="-1.4" data-blinkable="true" data-gaze-range="2.6">' +
        '<ellipse class="face-ink" cx="18.0" cy="-1.2" rx="4.3" ry="4.4" fill="#231F1D"/>' +
        '<path class="face-stroke" fill="none" stroke="#231F1D" stroke-width="2.4" stroke-linecap="round" d="M 12.8 -4.4 L 23.2 -4.8"/>' +
        '<circle class="face-highlight" cx="16.8" cy="-2.4" r="1.35" fill="#FFFDF8"/>' +
        '</g>' +
        '<g class="mouth-group" data-mouth-cy="6.0">' +
        '<path class="face-stroke" fill="none" stroke="#231F1D" stroke-width="2.5" stroke-linecap="round" d="M -5.4 6.0 Q 0 7.0, 5.8 5.0"/>' +
        '</g>',
      badgeMarkup:
        '<g class="badge-motion face-typing-dots">' +
        '<circle class="face-badge-fill" cx="-6.8" cy="1.2" r="2.2" fill="#231F1D"/>' +
        '<circle class="face-badge-fill" cx="0" cy="1.2" r="2.2" fill="#231F1D"/>' +
        '<circle class="face-badge-fill" cx="6.8" cy="1.2" r="2.2" fill="#231F1D"/>' +
        '</g>',
    },
  };

  return {
    EXPRESSION_ORDER: EXPRESSION_ORDER,
    THYCA_STATE_MAP: THYCA_STATE_MAP,
    SHARED_EXPRESSIONS: SHARED_EXPRESSIONS,
  };
});

(function (root, factory) {
  'use strict';
  const api = factory();
  if (typeof module === 'object' && module.exports) {
    module.exports = api;
  }
  if (root) {
    root.SolarOrbitSystem = api;
  }
})(typeof globalThis !== 'undefined' ? globalThis : this, function () {
  'use strict';

  const DEFAULT_PLANET_CENTERS = {
    sun: [100, 102],
    mercury: [100, 102],
    venus: [100, 102],
    earth: [100, 102],
    mars: [100, 102],
    jupiter: [100, 102],
    saturn: [98, 102],
    uranus: [92, 100],
    neptune: [100, 102],
    pluto: [100, 102],
  };

  function clamp(v, lo, hi) {
    if (v < lo) return lo;
    if (v > hi) return hi;
    return v;
  }

  function finiteOr(v, fallback) {
    return typeof v === 'number' && Number.isFinite(v) ? v : fallback;
  }

  function fmt(n) {
    if (!Number.isFinite(n)) return '0';
    const rounded = Math.round(n * 1000) / 1000;
    return Math.abs(rounded) < 0.0005 ? '0' : String(rounded);
  }

  function escapeAttr(val) {
    return String(val)
      .replace(/&/g, '&amp;')
      .replace(/"/g, '&quot;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;');
  }

  function getAttr(el, name) {
    if (!el) return null;
    if (typeof el.getAttribute === 'function') return el.getAttribute(name);
    if (el._attrs && Object.prototype.hasOwnProperty.call(el._attrs, name)) {
      return el._attrs[name];
    }
    return null;
  }

  function setAttr(el, name, val) {
    if (!el) return;
    if (typeof el.setAttribute === 'function') {
      el.setAttribute(name, String(val));
    } else if (el._attrs) {
      el._attrs[name] = String(val);
    }
  }

  function removeAttr(el, name) {
    if (!el) return;
    if (typeof el.removeAttribute === 'function') {
      el.removeAttribute(name);
    } else if (el._attrs) {
      delete el._attrs[name];
    }
  }

  function keplerSpeed(radius, direction) {
    const r = clamp(finiteOr(Number(radius), 74), 46, 95);
    const dir = direction !== undefined && Number(direction) < 0 ? -1 : 1;
    return Number((dir * 1.05 * Math.pow(74 / r, 1.5)).toFixed(3));
  }

  function normalizeOrbitSpec(rawSpec, planetId) {
    const raw = rawSpec || {};
    const center =
      (planetId && DEFAULT_PLANET_CENTERS[planetId]) || DEFAULT_PLANET_CENTERS.earth;
    const cx = finiteOr(
      raw.cx !== undefined && raw.cx !== null && raw.cx !== '' ? Number(raw.cx) : NaN,
      center[0]
    );
    const cy = finiteOr(
      raw.cy !== undefined && raw.cy !== null && raw.cy !== '' ? Number(raw.cy) : NaN,
      center[1]
    );
    const rawRx =
      raw.radius !== undefined && raw.radius !== null && raw.radius !== ''
        ? Number(raw.radius)
        : raw.rx !== undefined && raw.rx !== null && raw.rx !== ''
          ? Number(raw.rx)
          : NaN;
    const rx = Number(clamp(finiteOr(rawRx, 74), 40, 95).toFixed(2));

    let ry;
    let inclinationDeg;
    const hasExplicitRy =
      raw.ry !== undefined && raw.ry !== null && raw.ry !== '' && Number.isFinite(Number(raw.ry));
    const hasExplicitIncl =
      raw.inclinationDeg !== undefined &&
      raw.inclinationDeg !== null &&
      raw.inclinationDeg !== '' &&
      Number.isFinite(Number(raw.inclinationDeg));

    if (hasExplicitIncl && !hasExplicitRy) {
      inclinationDeg = Number(clamp(Number(raw.inclinationDeg), 0, 86).toFixed(1));
      ry = Number(clamp(rx * Math.cos((inclinationDeg * Math.PI) / 180), 4, 90).toFixed(2));
    } else if (hasExplicitRy) {
      ry = Number(clamp(Number(raw.ry), 4, 90).toFixed(2));
      inclinationDeg = Number(((Math.acos(clamp(ry / rx, 0, 1)) * 180) / Math.PI).toFixed(1));
    } else {
      inclinationDeg = 70;
      ry = Number(clamp(rx * Math.cos((inclinationDeg * Math.PI) / 180), 4, 90).toFixed(2));
    }

    const rawTilt =
      raw.tiltDeg !== undefined && raw.tiltDeg !== null && raw.tiltDeg !== ''
        ? Number(raw.tiltDeg)
        : raw.tilt !== undefined && raw.tilt !== null && raw.tilt !== ''
          ? Number(raw.tilt)
          : NaN;
    const tiltDeg = Number(clamp(finiteOr(rawTilt, 0), -180, 180).toFixed(2));

    const rawEcc =
      raw.eccentricity !== undefined && raw.eccentricity !== null && raw.eccentricity !== ''
        ? Number(raw.eccentricity)
        : raw.ecc !== undefined && raw.ecc !== null && raw.ecc !== ''
          ? Number(raw.ecc)
          : NaN;
    const eccentricity = Number(clamp(finiteOr(rawEcc, 0), 0, 0.42).toFixed(3));

    const explicitDir =
      raw.direction !== undefined && raw.direction !== null && raw.direction !== ''
        ? Number(raw.direction) < 0
          ? -1
          : 1
        : null;

    let speed;
    if (
      raw.speed !== undefined &&
      raw.speed !== null &&
      raw.speed !== '' &&
      Number.isFinite(Number(raw.speed))
    ) {
      let spd = Number(raw.speed);
      if (explicitDir === -1 && spd > 0) {
        spd = -spd;
      } else if (explicitDir === 1 && spd < 0) {
        spd = -spd;
      }
      speed = Number(clamp(spd, -6, 6).toFixed(3));
    } else {
      speed = keplerSpeed(rx, explicitDir !== null ? explicitDir : 1);
    }

    let phase;
    let phaseDeg;
    if (
      raw.phaseDeg !== undefined &&
      raw.phaseDeg !== null &&
      raw.phaseDeg !== '' &&
      Number.isFinite(Number(raw.phaseDeg))
    ) {
      phaseDeg = Number(Number(raw.phaseDeg).toFixed(1));
      phase = Number(((phaseDeg * Math.PI) / 180).toFixed(4));
    } else {
      phase = Number(
        finiteOr(
          raw.phase !== undefined && raw.phase !== null && raw.phase !== ''
            ? Number(raw.phase)
            : NaN,
          0
        ).toFixed(4)
      );
      phaseDeg = Number(((phase * 180) / Math.PI).toFixed(1));
    }

    const depthScale = Number(
      clamp(
        finiteOr(
          raw.depthScale !== undefined && raw.depthScale !== null && raw.depthScale !== ''
            ? Number(raw.depthScale)
            : NaN,
          0.2
        ),
        0,
        0.5
      ).toFixed(3)
    );

    const baseX = finiteOr(
      raw.baseX !== undefined && raw.baseX !== null && raw.baseX !== '' ? Number(raw.baseX) : NaN,
      0
    );
    const baseY = finiteOr(
      raw.baseY !== undefined && raw.baseY !== null && raw.baseY !== '' ? Number(raw.baseY) : NaN,
      0
    );

    const alignTangent = raw.alignTangent === true || raw.alignTangent === '1' || raw.alignTangent === 'true';
    const selfSpinDeg = Number(
      clamp(
        finiteOr(
          raw.selfSpinDeg !== undefined && raw.selfSpinDeg !== null && raw.selfSpinDeg !== ''
            ? Number(raw.selfSpinDeg)
            : NaN,
          0
        ),
        -360,
        360
      ).toFixed(2)
    );
    const trackEye = raw.trackEye === true || raw.trackEye === '1' || raw.trackEye === 'true';

    return {
      id: raw.id ? String(raw.id) : '',
      cx: cx,
      cy: cy,
      radius: rx,
      rx: rx,
      ry: ry,
      inclinationDeg: inclinationDeg,
      tiltDeg: tiltDeg,
      eccentricity: eccentricity,
      direction: speed < 0 ? -1 : 1,
      speed: speed,
      phase: phase,
      phaseDeg: phaseDeg,
      depthScale: depthScale,
      baseX: baseX,
      baseY: baseY,
      alignTangent: alignTangent,
      selfSpinDeg: selfSpinDeg,
      trackEye: trackEye,
    };
  }

  function sampleOrbit(spec, elapsedSec) {
    const t = finiteOr(Number(elapsedSec), 0);
    const theta = spec.phase + t * spec.speed;
    const e = spec.eccentricity || 0;
    const thetaEff = e > 0 ? theta + 2 * e * Math.sin(theta) : theta;
    const semiMinor = e > 0 ? Math.sqrt(Math.max(0.25, 1 - e * e)) : 1;
    const cosE = Math.cos(thetaEff);
    const sinE = Math.sin(thetaEff);
    const lx = spec.rx * cosE - spec.rx * e * 0.55;
    const ly = spec.ry * semiMinor * sinE;
    const tiltRad = (spec.tiltDeg * Math.PI) / 180;
    const cosT = Math.cos(tiltRad);
    const sinT = Math.sin(tiltRad);
    const px = spec.cx + lx * cosT - ly * sinT;
    const py = spec.cy + lx * sinT + ly * cosT;
    const z = sinE;
    const inFront = z >= 0;
    const scale = clamp(1 + spec.depthScale * z, 0.5, 1.8);

    let angleDeg = 0;
    if (spec.alignTangent) {
      const dirSign = spec.speed < 0 ? -1 : 1;
      const dTheta = dirSign * (1 + 2 * e * Math.cos(theta));
      const dlx = -spec.rx * sinE * dTheta;
      const dly = spec.ry * semiMinor * cosE * dTheta;
      const dpx = dlx * cosT - dly * sinT;
      const dpy = dlx * sinT + dly * cosT;
      if (Math.abs(dpx) > 1e-6 || Math.abs(dpy) > 1e-6) {
        angleDeg = (Math.atan2(dpy, dpx) * 180) / Math.PI;
      }
    } else if (spec.selfSpinDeg) {
      angleDeg = (t * spec.selfSpinDeg) % 360;
    }

    return {
      px: px,
      py: py,
      z: z,
      inFront: inFront,
      scale: scale,
      angleDeg: angleDeg,
    };
  }

  function buildOrbitTransform(sample, baseX, baseY) {
    const bx = finiteOr(Number(baseX), 0);
    const by = finiteOr(Number(baseY), 0);
    const parts = ['translate(' + fmt(sample.px) + ', ' + fmt(sample.py) + ')'];
    if (Math.abs(sample.angleDeg) >= 0.05) {
      parts.push('rotate(' + fmt(sample.angleDeg) + ')');
    }
    parts.push('scale(' + fmt(sample.scale) + ')');
    if (Math.abs(bx) >= 0.001 || Math.abs(by) >= 0.001) {
      parts.push('translate(' + fmt(-bx) + ', ' + fmt(-by) + ')');
    }
    return parts.join(' ');
  }

  function readOrbitSpecFromElement(el) {
    const rawCx = getAttr(el, 'data-orbit-cx');
    const rawCy = getAttr(el, 'data-orbit-cy');
    const rawRx = getAttr(el, 'data-orbit-rx');
    const rawRy = getAttr(el, 'data-orbit-ry');
    const rawIncl = getAttr(el, 'data-orbit-inclination');
    const rawTilt = getAttr(el, 'data-orbit-tilt');
    const rawEcc = getAttr(el, 'data-orbit-ecc');
    const rawSpeed = getAttr(el, 'data-orbit-speed');
    const rawPhase = getAttr(el, 'data-orbit-phase');
    const rawBaseX = getAttr(el, 'data-orbit-base-x');
    const rawBaseY = getAttr(el, 'data-orbit-base-y');
    const rawDepth = getAttr(el, 'data-orbit-depth-scale');
    const rawAlign = getAttr(el, 'data-orbit-align-tangent');
    const rawSpin = getAttr(el, 'data-orbit-self-spin');
    const rawTrack = getAttr(el, 'data-orbit-track-eye');
    const rawId = getAttr(el, 'data-orbit-id');
    return normalizeOrbitSpec({
      id: rawId || '',
      cx: rawCx !== null ? Number(rawCx) : 100,
      cy: rawCy !== null ? Number(rawCy) : 100,
      rx: rawRx !== null ? Number(rawRx) : 66,
      ry: rawRy !== null ? Number(rawRy) : undefined,
      inclinationDeg: rawRy === null && rawIncl !== null ? Number(rawIncl) : undefined,
      tiltDeg: rawTilt !== null ? Number(rawTilt) : 0,
      eccentricity: rawEcc !== null ? Number(rawEcc) : 0,
      speed: rawSpeed !== null ? Number(rawSpeed) : 0.9,
      phase: rawPhase !== null ? Number(rawPhase) : 0,
      baseX: rawBaseX !== null ? Number(rawBaseX) : rawCx !== null ? Number(rawCx) : 100,
      baseY: rawBaseY !== null ? Number(rawBaseY) : rawCy !== null ? Number(rawCy) : 100,
      depthScale: rawDepth !== null ? Number(rawDepth) : 0.2,
      alignTangent: rawAlign === '1' || rawAlign === 'true',
      selfSpinDeg: rawSpin !== null ? Number(rawSpin) : 0,
      trackEye: rawTrack === '1' || rawTrack === 'true',
    });
  }

  function writeOrbitSpecToElement(el, spec) {
    if (!el || !spec) return;
    if (spec.id) {
      setAttr(el, 'data-orbit-id', spec.id);
    }
    setAttr(el, 'data-orbit-cx', fmt(spec.cx));
    setAttr(el, 'data-orbit-cy', fmt(spec.cy));
    setAttr(el, 'data-orbit-rx', fmt(spec.rx));
    setAttr(el, 'data-orbit-ry', fmt(spec.ry));
    setAttr(el, 'data-orbit-inclination', fmt(spec.inclinationDeg));
    setAttr(el, 'data-orbit-tilt', fmt(spec.tiltDeg));
    setAttr(el, 'data-orbit-ecc', fmt(spec.eccentricity));
    setAttr(el, 'data-orbit-speed', fmt(spec.speed));
    setAttr(el, 'data-orbit-phase', fmt(spec.phase));
    setAttr(el, 'data-orbit-base-x', fmt(spec.baseX));
    setAttr(el, 'data-orbit-base-y', fmt(spec.baseY));
    setAttr(el, 'data-orbit-depth-scale', fmt(spec.depthScale));
    if (spec.alignTangent) {
      setAttr(el, 'data-orbit-align-tangent', '1');
    } else {
      removeAttr(el, 'data-orbit-align-tangent');
    }
    if (spec.selfSpinDeg) {
      setAttr(el, 'data-orbit-self-spin', fmt(spec.selfSpinDeg));
    } else {
      removeAttr(el, 'data-orbit-self-spin');
    }
    if (spec.trackEye) {
      setAttr(el, 'data-orbit-track-eye', '1');
    } else {
      removeAttr(el, 'data-orbit-track-eye');
    }
  }

  function buildOrbitActorMarkup(rawSpec, planetId) {
    const spec = normalizeOrbitSpec(rawSpec, planetId);
    const sample0 = sampleOrbit(spec, 0);
    const tf = buildOrbitTransform(sample0, spec.baseX, spec.baseY);
    const attrs = ['class="orbit-actor"'];
    if (spec.id) {
      attrs.push('data-orbit-id="' + escapeAttr(spec.id) + '"');
    }
    attrs.push('data-orbit-cx="' + fmt(spec.cx) + '"');
    attrs.push('data-orbit-cy="' + fmt(spec.cy) + '"');
    attrs.push('data-orbit-rx="' + fmt(spec.rx) + '"');
    attrs.push('data-orbit-ry="' + fmt(spec.ry) + '"');
    attrs.push('data-orbit-inclination="' + fmt(spec.inclinationDeg) + '"');
    attrs.push('data-orbit-tilt="' + fmt(spec.tiltDeg) + '"');
    attrs.push('data-orbit-ecc="' + fmt(spec.eccentricity) + '"');
    attrs.push('data-orbit-speed="' + fmt(spec.speed) + '"');
    attrs.push('data-orbit-phase="' + fmt(spec.phase) + '"');
    attrs.push('data-orbit-base-x="' + fmt(spec.baseX) + '"');
    attrs.push('data-orbit-base-y="' + fmt(spec.baseY) + '"');
    attrs.push('data-orbit-depth-scale="' + fmt(spec.depthScale) + '"');
    if (spec.alignTangent) {
      attrs.push('data-orbit-align-tangent="1"');
    }
    if (spec.selfSpinDeg) {
      attrs.push('data-orbit-self-spin="' + fmt(spec.selfSpinDeg) + '"');
    }
    if (spec.trackEye) {
      attrs.push('data-orbit-track-eye="1"');
    }
    attrs.push('transform="' + tf + '"');
    const body = rawSpec && rawSpec.markup ? String(rawSpec.markup) : '';
    return {
      spec: spec,
      sample: sample0,
      inFront: sample0.inFront,
      xml: '<g ' + attrs.join(' ') + '>' + body + '</g>',
    };
  }

  function compileOrbitActors(orbitsArray, planetId) {
    if (!Array.isArray(orbitsArray) || orbitsArray.length === 0) {
      return { backXml: '', frontXml: '', count: 0 };
    }
    let backXml = '';
    let frontXml = '';
    for (let i = 0; i < orbitsArray.length; i += 1) {
      const built = buildOrbitActorMarkup(orbitsArray[i], planetId);
      if (built.inFront) {
        frontXml += built.xml;
      } else {
        backXml += built.xml;
      }
    }
    return {
      backXml: backXml,
      frontXml: frontXml,
      count: orbitsArray.length,
    };
  }

  return {
    DEFAULT_PLANET_CENTERS: DEFAULT_PLANET_CENTERS,
    keplerSpeed: keplerSpeed,
    normalizeOrbitSpec: normalizeOrbitSpec,
    sampleOrbit: sampleOrbit,
    buildOrbitTransform: buildOrbitTransform,
    readOrbitSpecFromElement: readOrbitSpecFromElement,
    writeOrbitSpecToElement: writeOrbitSpecToElement,
    buildOrbitActorMarkup: buildOrbitActorMarkup,
    compileOrbitActors: compileOrbitActors,
  };
});

(function (root, factory) {
  'use strict';
  const api = factory();
  if (typeof module === 'object' && module.exports) {
    module.exports = api;
  }
  if (root) {
    root.SolarRingSystem = api;
  }
})(typeof globalThis !== 'undefined' ? globalThis : this, function () {
  'use strict';

  const SVG_NS = 'http://www.w3.org/2000/svg';
  const RING_STYLES = ['band', 'wire', 'cassini', 'multi-wire', 'dust', 'arcs', 'debris'];

  const DEFAULT_RING_PRESETS = {
    sun: {
      enabled: false,
      style: 'band',
      cx: 100,
      cy: 102,
      radius: 82,
      inclinationDeg: 76,
      tiltDeg: -18,
      bandWidth: 4,
      strokeWidth: 2.2,
      strokeColor: '',
      fillColor: '#FDE68A',
      outerFillColor: '',
      opacity: 0.85,
      dashed: false,
    },
    mercury: {
      enabled: false,
      style: 'band',
      cx: 100,
      cy: 102,
      radius: 76,
      inclinationDeg: 76,
      tiltDeg: -20,
      bandWidth: 3.5,
      strokeWidth: 2.2,
      strokeColor: '',
      fillColor: '#F8D49D',
      outerFillColor: '',
      opacity: 0.85,
      dashed: false,
    },
    venus: {
      enabled: false,
      style: 'band',
      cx: 100,
      cy: 102,
      radius: 78,
      inclinationDeg: 76,
      tiltDeg: -16,
      bandWidth: 4.5,
      strokeWidth: 2.2,
      strokeColor: '',
      fillColor: '#F5E1A4',
      outerFillColor: '',
      opacity: 0.85,
      dashed: false,
    },
    earth: {
      enabled: false,
      style: 'band',
      cx: 100,
      cy: 102,
      radius: 78,
      inclinationDeg: 76,
      tiltDeg: -22,
      bandWidth: 4,
      strokeWidth: 2.2,
      strokeColor: '',
      fillColor: '#BAE6FD',
      outerFillColor: '',
      opacity: 0.85,
      dashed: false,
    },
    mars: {
      enabled: false,
      style: 'debris',
      cx: 100,
      cy: 103,
      radius: 81,
      inclinationDeg: 75.5,
      tiltDeg: -25.2,
      bandWidth: 7.4,
      strokeWidth: 1.65,
      strokeColor: '',
      fillColor: '#C8A58C',
      outerFillColor: '',
      opacity: 0.96,
      dashed: false,
    },
    jupiter: {
      enabled: false,
      style: 'dust',
      cx: 100,
      cy: 102,
      radius: 76,
      inclinationDeg: 79,
      tiltDeg: -3.5,
      bandWidth: 4.5,
      strokeWidth: 1.35,
      strokeColor: '',
      fillColor: '#CFA27A',
      outerFillColor: '',
      opacity: 0.68,
      dashed: false,
    },
    saturn: {
      enabled: true,
      style: 'cassini',
      cx: 99,
      cy: 105,
      radius: 78.5,
      inclinationDeg: 75.8,
      tiltDeg: -26.7,
      bandWidth: 11,
      strokeWidth: 2.1,
      strokeColor: '',
      fillColor: '#F6E5CA',
      outerFillColor: '#E7CEA9',
      opacity: 1,
      dashed: false,
    },
    uranus: {
      enabled: true,
      style: 'multi-wire',
      cx: 96,
      cy: 100,
      radius: 73.5,
      inclinationDeg: 80.5,
      tiltDeg: -82.2,
      bandWidth: 0,
      strokeWidth: 2.4,
      strokeColor: '',
      fillColor: '#D8EEF5',
      outerFillColor: '',
      opacity: 1,
      dashed: false,
    },
    neptune: {
      enabled: false,
      style: 'arcs',
      cx: 100,
      cy: 102,
      radius: 86,
      inclinationDeg: 76.5,
      tiltDeg: -28.3,
      bandWidth: 0,
      strokeWidth: 1.4,
      strokeColor: '',
      fillColor: '#7DD3FC',
      outerFillColor: '',
      opacity: 0.86,
      dashed: false,
    },
    pluto: {
      enabled: false,
      style: 'band',
      cx: 100,
      cy: 102,
      radius: 76,
      inclinationDeg: 75,
      tiltDeg: -22,
      bandWidth: 3,
      strokeWidth: 2.0,
      strokeColor: '',
      fillColor: '#DDD2B6',
      outerFillColor: '',
      opacity: 0.8,
      dashed: false,
    },
  };

  function clamp(v, lo, hi) {
    if (v < lo) return lo;
    if (v > hi) return hi;
    return v;
  }

  function finiteOr(v, fallback) {
    return typeof v === 'number' && Number.isFinite(v) ? v : fallback;
  }

  function fmt(n) {
    if (!Number.isFinite(n)) return '0';
    const rounded = Math.round(n * 100) / 100;
    return Math.abs(rounded) < 0.005 ? '0' : String(rounded);
  }

  function escapeAttr(val) {
    return String(val)
      .replace(/&/g, '&amp;')
      .replace(/"/g, '&quot;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;');
  }

  function getAttr(el, name) {
    if (!el) return null;
    if (typeof el.getAttribute === 'function') return el.getAttribute(name);
    if (el._attrs && Object.prototype.hasOwnProperty.call(el._attrs, name)) {
      return el._attrs[name];
    }
    return null;
  }

  function shadeHex(hex, factor) {
    const clean = String(hex || '').trim();
    if (!/^#[0-9a-fA-F]{6}$/.test(clean)) return '#E7CEA9';
    const r = Math.round(clamp(parseInt(clean.slice(1, 3), 16) * factor, 0, 255));
    const g = Math.round(clamp(parseInt(clean.slice(3, 5), 16) * factor, 0, 255));
    const b = Math.round(clamp(parseInt(clean.slice(5, 7), 16) * factor, 0, 255));
    return (
      '#' +
      [r, g, b]
        .map(function (c) {
          return c.toString(16).padStart(2, '0');
        })
        .join('')
        .toUpperCase()
    );
  }

  function normalizeStyle(rawStyle, fallbackStyle, bandWidth) {
    const candidate = String(rawStyle || '').trim();
    if (RING_STYLES.indexOf(candidate) !== -1) return candidate;
    if (RING_STYLES.indexOf(fallbackStyle) !== -1) return fallbackStyle;
    return bandWidth <= 0.4 ? 'wire' : 'band';
  }

  function cloneSpec(spec) {
    return {
      enabled: Boolean(spec.enabled),
      style: spec.style,
      cx: spec.cx,
      cy: spec.cy,
      radius: spec.radius,
      rx: spec.rx,
      ry: spec.ry,
      inclinationDeg: spec.inclinationDeg,
      tiltDeg: spec.tiltDeg,
      bandWidth: spec.bandWidth,
      strokeWidth: spec.strokeWidth,
      strokeColor: spec.strokeColor,
      fillColor: spec.fillColor,
      outerFillColor: spec.outerFillColor || '',
      opacity: spec.opacity,
      dashed: Boolean(spec.dashed),
    };
  }

  function getDefaultRingSpec(planetId) {
    const base =
      (planetId && DEFAULT_RING_PRESETS[planetId]) || DEFAULT_RING_PRESETS.earth;
    return normalizeRingSpec(base, planetId);
  }

  function normalizeRingSpec(rawSpec, planetId) {
    const base =
      (planetId && DEFAULT_RING_PRESETS[planetId]) || DEFAULT_RING_PRESETS.earth;
    const raw = rawSpec || {};
    const enabled =
      raw.enabled !== undefined
        ? raw.enabled === true || raw.enabled === '1' || raw.enabled === 'true'
        : Boolean(base.enabled);

    const cx = finiteOr(
      raw.cx !== undefined && raw.cx !== null && raw.cx !== '' ? Number(raw.cx) : NaN,
      base.cx
    );
    const cy = finiteOr(
      raw.cy !== undefined && raw.cy !== null && raw.cy !== '' ? Number(raw.cy) : NaN,
      base.cy
    );

    const rawRx =
      raw.radius !== undefined && raw.radius !== null && raw.radius !== ''
        ? Number(raw.radius)
        : raw.rx !== undefined && raw.rx !== null && raw.rx !== ''
          ? Number(raw.rx)
          : NaN;
    const rx = Number(clamp(finiteOr(rawRx, base.radius), 56, 95).toFixed(2));

    let ry;
    let inclinationDeg;
    const hasExplicitRy =
      raw.ry !== undefined && raw.ry !== null && raw.ry !== '' && Number.isFinite(Number(raw.ry));
    const hasExplicitIncl =
      raw.inclinationDeg !== undefined &&
      raw.inclinationDeg !== null &&
      raw.inclinationDeg !== '' &&
      Number.isFinite(Number(raw.inclinationDeg));

    if (hasExplicitIncl && !hasExplicitRy) {
      inclinationDeg = Number(clamp(Number(raw.inclinationDeg), 0, 86).toFixed(1));
      ry = Number(clamp(rx * Math.cos((inclinationDeg * Math.PI) / 180), 5, 88).toFixed(2));
    } else if (hasExplicitRy) {
      ry = Number(clamp(Number(raw.ry), 5, 88).toFixed(2));
      inclinationDeg = Number(((Math.acos(clamp(ry / rx, 0, 1)) * 180) / Math.PI).toFixed(1));
    } else {
      inclinationDeg = Number(clamp(base.inclinationDeg, 0, 86).toFixed(1));
      ry = Number(clamp(rx * Math.cos((inclinationDeg * Math.PI) / 180), 5, 88).toFixed(2));
    }

    const rawTilt =
      raw.tiltDeg !== undefined && raw.tiltDeg !== null && raw.tiltDeg !== ''
        ? Number(raw.tiltDeg)
        : raw.tilt !== undefined && raw.tilt !== null && raw.tilt !== ''
          ? Number(raw.tilt)
          : NaN;
    const tiltDeg = Number(clamp(finiteOr(rawTilt, base.tiltDeg), -180, 180).toFixed(2));

    const bandWidth = Number(
      clamp(
        finiteOr(
          raw.bandWidth !== undefined && raw.bandWidth !== null && raw.bandWidth !== ''
            ? Number(raw.bandWidth)
            : NaN,
          base.bandWidth
        ),
        0,
        18
      ).toFixed(2)
    );

    const strokeWidth = Number(
      clamp(
        finiteOr(
          raw.strokeWidth !== undefined && raw.strokeWidth !== null && raw.strokeWidth !== ''
            ? Number(raw.strokeWidth)
            : NaN,
          base.strokeWidth
        ),
        0.8,
        6
      ).toFixed(2)
    );

    const strokeColor =
      raw.strokeColor !== undefined && raw.strokeColor !== null
        ? String(raw.strokeColor).trim()
        : base.strokeColor;
    const fillColor =
      raw.fillColor !== undefined && raw.fillColor !== null && String(raw.fillColor).trim() !== ''
        ? String(raw.fillColor).trim()
        : base.fillColor;
    const outerFillColor =
      raw.outerFillColor !== undefined && raw.outerFillColor !== null
        ? String(raw.outerFillColor).trim()
        : base.outerFillColor || '';
    const opacity = Number(
      clamp(
        finiteOr(
          raw.opacity !== undefined && raw.opacity !== null && raw.opacity !== ''
            ? Number(raw.opacity)
            : NaN,
          base.opacity
        ),
        0.1,
        1
      ).toFixed(2)
    );
    const dashed =
      raw.dashed !== undefined
        ? raw.dashed === true || raw.dashed === '1' || raw.dashed === 'true'
        : Boolean(base.dashed);

    const style = normalizeStyle(raw.style, base.style, bandWidth);

    return {
      enabled: enabled,
      style: style,
      cx: cx,
      cy: cy,
      radius: rx,
      rx: rx,
      ry: ry,
      inclinationDeg: inclinationDeg,
      tiltDeg: tiltDeg,
      bandWidth: bandWidth,
      strokeWidth: strokeWidth,
      strokeColor: strokeColor,
      fillColor: fillColor,
      outerFillColor: outerFillColor,
      opacity: opacity,
      dashed: dashed,
    };
  }

  function ellipsePoint(cx, cy, rx, ry, cosT, sinT, thetaRad) {
    const lx = rx * Math.cos(thetaRad);
    const ly = ry * Math.sin(thetaRad);
    return {
      x: cx + lx * cosT - ly * sinT,
      y: cy + lx * sinT + ly * cosT,
    };
  }

  function buildArcSegment(cx, cy, rx, ry, tiltDeg, cosT, sinT, startDeg, endDeg) {
    const p1 = ellipsePoint(cx, cy, rx, ry, cosT, sinT, (startDeg * Math.PI) / 180);
    const p2 = ellipsePoint(cx, cy, rx, ry, cosT, sinT, (endDeg * Math.PI) / 180);
    const largeArc = Math.abs(endDeg - startDeg) > 180 ? 1 : 0;
    return (
      'M ' +
      fmt(p1.x) +
      ' ' +
      fmt(p1.y) +
      ' A ' +
      fmt(rx) +
      ' ' +
      fmt(ry) +
      ' ' +
      fmt(tiltDeg) +
      ' ' +
      largeArc +
      ' 1 ' +
      fmt(p2.x) +
      ' ' +
      fmt(p2.y)
    );
  }

  function buildHalfArcs(cx, cy, rx, ry, tiltDeg, cosT, sinT) {
    const lx = cx - rx * cosT;
    const ly = cy - rx * sinT;
    const rpx = cx + rx * cosT;
    const rpy = cy + rx * sinT;
    return {
      lx: lx,
      ly: ly,
      rxPt: rpx,
      ryPt: rpy,
      backArc:
        'M ' +
        fmt(lx) +
        ' ' +
        fmt(ly) +
        ' A ' +
        fmt(rx) +
        ' ' +
        fmt(ry) +
        ' ' +
        fmt(tiltDeg) +
        ' 0 1 ' +
        fmt(rpx) +
        ' ' +
        fmt(rpy),
      frontArc:
        'M ' +
        fmt(rpx) +
        ' ' +
        fmt(rpy) +
        ' A ' +
        fmt(rx) +
        ' ' +
        fmt(ry) +
        ' ' +
        fmt(tiltDeg) +
        ' 0 1 ' +
        fmt(lx) +
        ' ' +
        fmt(ly),
    };
  }

  function buildRockShardPath(px, py, size, rotDeg) {
    const r = (rotDeg * Math.PI) / 180;
    const c = Math.cos(r);
    const s = Math.sin(r);
    const pts = [
      [-1.05, -0.32],
      [-0.22, -0.96],
      [0.94, -0.48],
      [1.06, 0.44],
      [-0.42, 0.92],
    ];
    return (
      pts
        .map(function (pt, idx) {
          const x = px + (pt[0] * c - pt[1] * s) * size;
          const y = py + (pt[0] * s + pt[1] * c) * size;
          return (idx === 0 ? 'M ' : 'L ') + fmt(x) + ' ' + fmt(y);
        })
        .join(' ') + ' Z'
    );
  }

  function buildDebrisChunks(spec, aspect, cosT, sinT, entries) {
    return entries.map(function (e) {
      const rChunk = clamp(spec.rx + e.offset, 54, 94);
      const ryChunk = clamp(rChunk * aspect, 4.2, 88);
      const pt = ellipsePoint(spec.cx, spec.cy, rChunk, ryChunk, cosT, sinT, (e.deg * Math.PI) / 180);
      return {
        d: buildRockShardPath(pt.x, pt.y, e.size, spec.tiltDeg + e.rot),
        fill: e.fill,
        micro: Boolean(e.micro),
      };
    });
  }

  function buildBandHalfPaths(cx, cy, rxIn, ryIn, rxOut, ryOut, tiltDeg, cosT, sinT) {
    const outer = buildHalfArcs(cx, cy, rxOut, ryOut, tiltDeg, cosT, sinT);
    const inner = buildHalfArcs(cx, cy, rxIn, ryIn, tiltDeg, cosT, sinT);
    const backBandPath =
      outer.backArc +
      ' L ' +
      fmt(inner.rxPt) +
      ' ' +
      fmt(inner.ryPt) +
      ' A ' +
      fmt(rxIn) +
      ' ' +
      fmt(ryIn) +
      ' ' +
      fmt(tiltDeg) +
      ' 0 0 ' +
      fmt(inner.lx) +
      ' ' +
      fmt(inner.ly) +
      ' Z';
    const frontBandPath =
      outer.frontArc +
      ' L ' +
      fmt(inner.lx) +
      ' ' +
      fmt(inner.ly) +
      ' A ' +
      fmt(rxIn) +
      ' ' +
      fmt(ryIn) +
      ' ' +
      fmt(tiltDeg) +
      ' 0 0 ' +
      fmt(inner.rxPt) +
      ' ' +
      fmt(inner.ryPt) +
      ' Z';
    return {
      outer: outer,
      inner: inner,
      backBandPath: backBandPath,
      frontBandPath: frontBandPath,
    };
  }

  function computeRingGeometry(spec) {
    const tiltRad = (spec.tiltDeg * Math.PI) / 180;
    const cosT = Math.cos(tiltRad);
    const sinT = Math.sin(tiltRad);
    const aspect = spec.ry / spec.rx;
    const center = buildHalfArcs(spec.cx, spec.cy, spec.rx, spec.ry, spec.tiltDeg, cosT, sinT);

    if (spec.style === 'multi-wire' && spec.bandWidth <= 0.4) {
      const inner1Rx = Number(clamp(spec.rx * 0.875, 56, spec.rx - 4).toFixed(2));
      const inner1Ry = Number(clamp(inner1Rx * aspect, 4.2, 88).toFixed(2));
      const inner2Rx = Number(clamp(spec.rx * 0.8, 55, inner1Rx - 3.5).toFixed(2));
      const inner2Ry = Number(clamp(inner2Rx * aspect, 3.8, 88).toFixed(2));
      return {
        isBand: false,
        style: 'multi-wire',
        backCenterArc: center.backArc,
        frontCenterArc: center.frontArc,
        subRings: [
          {
            rx: inner1Rx,
            ry: inner1Ry,
            arcs: buildHalfArcs(spec.cx, spec.cy, inner1Rx, inner1Ry, spec.tiltDeg, cosT, sinT),
            strokeFactor: 0.56,
            strokeOpacity: 0.72,
          },
          {
            rx: inner2Rx,
            ry: inner2Ry,
            arcs: buildHalfArcs(spec.cx, spec.cy, inner2Rx, inner2Ry, spec.tiltDeg, cosT, sinT),
            strokeFactor: 0.4,
            strokeOpacity: 0.44,
          },
        ],
      };
    }

    if (spec.style === 'arcs' && spec.bandWidth <= 0.4) {
      const innerRx = Number(clamp(spec.rx * 0.84, 57, spec.rx - 5).toFixed(2));
      const innerRy = Number(clamp(innerRx * aspect, 4.2, 88).toFixed(2));
      const adamsSectors = [
        { name: 'courage', startDeg: 14, endDeg: 22, widthFactor: 1.75, opacity: 0.78 },
        { name: 'liberte', startDeg: 30, endDeg: 43, widthFactor: 2.0, opacity: 0.88 },
        { name: 'egalite', startDeg: 49, endDeg: 66, widthFactor: 2.15, opacity: 0.92 },
        { name: 'fraternite', startDeg: 72, endDeg: 98, widthFactor: 2.3, opacity: 0.96 },
      ];
      return {
        isBand: false,
        style: 'arcs',
        backCenterArc: center.backArc,
        frontCenterArc: center.frontArc,
        innerRing: buildHalfArcs(spec.cx, spec.cy, innerRx, innerRy, spec.tiltDeg, cosT, sinT),
        frontArcClumps: adamsSectors.map(function (s) {
          return {
            name: s.name,
            widthFactor: s.widthFactor,
            opacity: s.opacity,
            d: buildArcSegment(
              spec.cx,
              spec.cy,
              spec.rx,
              spec.ry,
              spec.tiltDeg,
              cosT,
              sinT,
              s.startDeg,
              s.endDeg
            ),
          };
        }),
      };
    }

    if (spec.bandWidth <= 0.4) {
      return {
        isBand: false,
        style: 'wire',
        backCenterArc: center.backArc,
        frontCenterArc: center.frontArc,
      };
    }

    const halfW = spec.bandWidth * 0.5;
    const rxOut = Number(clamp(spec.rx + halfW, 56, 96).toFixed(2));
    const rxIn = Number(clamp(spec.rx - halfW, 48, rxOut - 2).toFixed(2));
    const ryOut = Number(clamp(rxOut * aspect, 4.5, 89).toFixed(2));
    const ryIn = Number(clamp(rxIn * aspect, 3.5, Math.max(3.6, ryOut - 0.5)).toFixed(2));

    if (spec.style === 'cassini' && rxOut - rxIn >= 6.5) {
      const totalW = rxOut - rxIn;
      const gapW = Number(clamp(totalW * 0.16, 1.5, 3.0).toFixed(2));
      const bW = Number(((totalW - gapW) * 0.6).toFixed(2));
      const rxBOut = Number((rxIn + bW).toFixed(2));
      const rxAIn = Number((rxBOut + gapW).toFixed(2));
      const rxGapMid = Number(((rxBOut + rxAIn) * 0.5).toFixed(2));
      const rxBMid = Number(((rxIn + rxBOut) * 0.5).toFixed(2));
      const ryBOut = Number(clamp(rxBOut * aspect, 3.8, ryOut - 0.5).toFixed(2));
      const ryAIn = Number(clamp(rxAIn * aspect, ryBOut + 0.15, ryOut - 0.3).toFixed(2));
      const ryGapMid = Number(clamp(rxGapMid * aspect, 3.9, ryOut - 0.35).toFixed(2));
      const ryBMid = Number(clamp(rxBMid * aspect, 3.7, ryBOut - 0.1).toFixed(2));

      const bBand = buildBandHalfPaths(spec.cx, spec.cy, rxIn, ryIn, rxBOut, ryBOut, spec.tiltDeg, cosT, sinT);
      const aBand = buildBandHalfPaths(spec.cx, spec.cy, rxAIn, ryAIn, rxOut, ryOut, spec.tiltDeg, cosT, sinT);
      const gapArcs = buildHalfArcs(spec.cx, spec.cy, rxGapMid, ryGapMid, spec.tiltDeg, cosT, sinT);
      const bSheen = buildHalfArcs(spec.cx, spec.cy, rxBMid, ryBMid, spec.tiltDeg, cosT, sinT);

      return {
        isBand: true,
        style: 'cassini',
        rxOut: rxOut,
        ryOut: ryOut,
        rxIn: rxIn,
        ryIn: ryIn,
        rxBOut: rxBOut,
        rxAIn: rxAIn,
        backCenterArc: center.backArc,
        frontCenterArc: center.frontArc,
        backOuterArc: aBand.outer.backArc,
        backInnerArc: bBand.inner.backArc,
        frontOuterArc: aBand.outer.frontArc,
        frontInnerArc: bBand.inner.frontArc,
        backBBandPath: bBand.backBandPath,
        frontBBandPath: bBand.frontBandPath,
        backABandPath: aBand.backBandPath,
        frontABandPath: aBand.frontBandPath,
        backGapArc: gapArcs.backArc,
        frontGapArc: gapArcs.frontArc,
        backSheenArc: bSheen.backArc,
        frontSheenArc: bSheen.frontArc,
        gapWidth: gapW,
      };
    }

    const fullBand = buildBandHalfPaths(spec.cx, spec.cy, rxIn, ryIn, rxOut, ryOut, spec.tiltDeg, cosT, sinT);

    if (spec.style === 'dust') {
      const gossRx = Number(clamp(rxOut + 3.2, rxOut + 1, 96).toFixed(2));
      const gossRy = Number(clamp(gossRx * aspect, 4.6, 89).toFixed(2));
      const gossamer = buildHalfArcs(spec.cx, spec.cy, gossRx, gossRy, spec.tiltDeg, cosT, sinT);
      return {
        isBand: true,
        style: 'dust',
        rxOut: rxOut,
        ryOut: ryOut,
        rxIn: rxIn,
        ryIn: ryIn,
        backCenterArc: center.backArc,
        frontCenterArc: center.frontArc,
        backBandPath: fullBand.backBandPath,
        frontBandPath: fullBand.frontBandPath,
        backGossamerArc: gossamer.backArc,
        frontGossamerArc: gossamer.frontArc,
      };
    }

    if (spec.style === 'debris') {
      const backChunks = buildDebrisChunks(spec, aspect, cosT, sinT, [
        { deg: 194, offset: 0.6, size: 3.1, rot: 18, fill: '#C4B5A5', micro: false },
        { deg: 214, offset: -1.4, size: 2.1, rot: -26, fill: '#D97A4A', micro: true },
        { deg: 326, offset: -1.2, size: 2.2, rot: 32, fill: '#B5A495', micro: true },
        { deg: 346, offset: 0.8, size: 3.3, rot: -14, fill: '#C4B5A5', micro: false },
      ]);
      const frontChunks = buildDebrisChunks(spec, aspect, cosT, sinT, [
        { deg: 10, offset: -0.5, size: 3.7, rot: 22, fill: '#C4B5A5', micro: false },
        { deg: 27, offset: 1.5, size: 2.2, rot: -34, fill: '#D97A4A', micro: true },
        { deg: 48, offset: -0.9, size: 3.3, rot: 14, fill: '#B5A495', micro: false },
        { deg: 70, offset: 1.1, size: 2.1, rot: -18, fill: '#E39C6B', micro: true },
        { deg: 94, offset: -0.4, size: 3.9, rot: 8, fill: '#C4B5A5', micro: false },
        { deg: 118, offset: 1.4, size: 2.3, rot: 38, fill: '#D97A4A', micro: true },
        { deg: 140, offset: -0.8, size: 3.2, rot: -22, fill: '#B5A495', micro: false },
        { deg: 160, offset: 0.9, size: 3.5, rot: 16, fill: '#C4B5A5', micro: false },
        { deg: 172, offset: -1.4, size: 2.0, rot: -40, fill: '#E39C6B', micro: true },
      ]);
      return {
        isBand: true,
        style: 'debris',
        rxOut: rxOut,
        ryOut: ryOut,
        rxIn: rxIn,
        ryIn: ryIn,
        backCenterArc: center.backArc,
        frontCenterArc: center.frontArc,
        backBandPath: fullBand.backBandPath,
        frontBandPath: fullBand.frontBandPath,
        backChunks: backChunks,
        frontChunks: frontChunks,
      };
    }

    return {
      isBand: true,
      style: 'band',
      rxOut: rxOut,
      ryOut: ryOut,
      rxIn: rxIn,
      ryIn: ryIn,
      backCenterArc: center.backArc,
      frontCenterArc: center.frontArc,
      backOuterArc: fullBand.outer.backArc,
      backInnerArc: fullBand.inner.backArc,
      frontOuterArc: fullBand.outer.frontArc,
      frontInnerArc: fullBand.inner.frontArc,
      backBandPath: fullBand.backBandPath,
      frontBandPath: fullBand.frontBandPath,
    };
  }

  function buildDataAttrs(spec, halfName) {
    const attrs = [
      'class="planet-ring-group planet-ring-' + halfName + '"',
      'data-ring-enabled="1"',
      'data-ring-style="' + escapeAttr(spec.style) + '"',
      'data-ring-cx="' + fmt(spec.cx) + '"',
      'data-ring-cy="' + fmt(spec.cy) + '"',
      'data-ring-rx="' + fmt(spec.rx) + '"',
      'data-ring-ry="' + fmt(spec.ry) + '"',
      'data-ring-inclination="' + fmt(spec.inclinationDeg) + '"',
      'data-ring-tilt="' + fmt(spec.tiltDeg) + '"',
      'data-ring-band-width="' + fmt(spec.bandWidth) + '"',
      'data-ring-stroke-width="' + fmt(spec.strokeWidth) + '"',
      'data-ring-stroke-color="' + escapeAttr(spec.strokeColor) + '"',
      'data-ring-fill-color="' + escapeAttr(spec.fillColor) + '"',
      'data-ring-opacity="' + fmt(spec.opacity) + '"',
    ];
    if (spec.outerFillColor) {
      attrs.push('data-ring-outer-fill-color="' + escapeAttr(spec.outerFillColor) + '"');
    }
    if (spec.dashed) {
      attrs.push('data-ring-dashed="1"');
    }
    if (spec.opacity < 0.999) {
      attrs.push('opacity="' + fmt(spec.opacity) + '"');
    }
    return attrs.join(' ');
  }

  function compileRingMarkup(rawSpec, planetId) {
    const spec = normalizeRingSpec(rawSpec, planetId);
    if (!spec.enabled) {
      return { spec: spec, backXml: '', frontXml: '' };
    }
    const geo = computeRingGeometry(spec);
    const strokeHex = spec.strokeColor || '#231F1D';
    const dashAttr = spec.dashed ? ' stroke-dasharray="10 6"' : '';
    const customStrokeCls = spec.strokeColor ? 'planet-ring-custom' : 'planet-ring';

    if (geo.style === 'multi-wire') {
      const iceCls = spec.strokeColor ? 'planet-ring-custom' : 'planet-ring planet-ring-ice';
      const iceHex = spec.strokeColor || '#2C3A45';
      const mainStyle =
        ' fill="none" stroke="' +
        escapeAttr(iceHex) +
        '" stroke-width="' +
        fmt(spec.strokeWidth) +
        '" stroke-linecap="round" stroke-linejoin="round"' +
        dashAttr;
      const backSubs = geo.subRings
        .map(function (sub) {
          const sw = fmt(Math.max(0.85, spec.strokeWidth * sub.strokeFactor));
          return (
            '<path class="' +
            iceCls +
            ' planet-ring-sub" fill="none" stroke="' +
            escapeAttr(iceHex) +
            '" stroke-width="' +
            sw +
            '" stroke-opacity="' +
            fmt(sub.strokeOpacity) +
            '" stroke-linecap="round" stroke-linejoin="round"' +
            dashAttr +
            ' d="' +
            sub.arcs.backArc +
            '"/>'
          );
        })
        .join('');
      const frontSubs = geo.subRings
        .map(function (sub) {
          const sw = fmt(Math.max(0.85, spec.strokeWidth * sub.strokeFactor));
          return (
            '<path class="' +
            iceCls +
            ' planet-ring-sub" fill="none" stroke="' +
            escapeAttr(iceHex) +
            '" stroke-width="' +
            sw +
            '" stroke-opacity="' +
            fmt(sub.strokeOpacity) +
            '" stroke-linecap="round" stroke-linejoin="round"' +
            dashAttr +
            ' d="' +
            sub.arcs.frontArc +
            '"/>'
          );
        })
        .join('');
      const backXml =
        '<g ' +
        buildDataAttrs(spec, 'back') +
        '>' +
        '<g class="planet-micro">' +
        backSubs +
        '</g>' +
        '<path class="' +
        iceCls +
        '"' +
        mainStyle +
        ' d="' +
        geo.backCenterArc +
        '"/>' +
        '</g>';
      const frontXml =
        '<g ' +
        buildDataAttrs(spec, 'front') +
        '>' +
        '<g class="planet-micro">' +
        frontSubs +
        '</g>' +
        '<path class="' +
        iceCls +
        '"' +
        mainStyle +
        ' d="' +
        geo.frontCenterArc +
        '"/>' +
        '</g>';
      return { spec: spec, backXml: backXml, frontXml: frontXml };
    }

    if (geo.style === 'arcs') {
      const arcCls = spec.strokeColor ? 'planet-ring-custom' : 'planet-ring-arc';
      const arcHex = spec.strokeColor || '#2563EB';
      const baseSw = fmt(Math.max(0.95, spec.strokeWidth * 0.88));
      const innerSw = fmt(Math.max(0.8, spec.strokeWidth * 0.68));
      const backXml =
        '<g ' +
        buildDataAttrs(spec, 'back') +
        '>' +
        '<g class="planet-micro">' +
        '<path class="' +
        arcCls +
        ' planet-ring-arc-inner" fill="none" stroke="' +
        escapeAttr(arcHex) +
        '" stroke-width="' +
        innerSw +
        '" stroke-opacity="0.28" stroke-linecap="round"' +
        dashAttr +
        ' d="' +
        geo.innerRing.backArc +
        '"/>' +
        '</g>' +
        '<path class="' +
        arcCls +
        ' planet-ring-arc-base" fill="none" stroke="' +
        escapeAttr(arcHex) +
        '" stroke-width="' +
        baseSw +
        '" stroke-opacity="0.38" stroke-linecap="round"' +
        dashAttr +
        ' d="' +
        geo.backCenterArc +
        '"/>' +
        '</g>';
      const clumpsXml = geo.frontArcClumps
        .map(function (c) {
          const clumpSw = fmt(Math.max(2.0, spec.strokeWidth * c.widthFactor));
          const coreSw = fmt(Math.max(0.9, spec.strokeWidth * 0.82));
          return (
            '<path class="' +
            arcCls +
            ' planet-ring-arc-clump" data-arc-name="' +
            escapeAttr(c.name) +
            '" fill="none" stroke="' +
            escapeAttr(arcHex) +
            '" stroke-width="' +
            clumpSw +
            '" stroke-opacity="' +
            fmt(c.opacity) +
            '" stroke-linecap="round" d="' +
            c.d +
            '"/>' +
            '<g class="planet-micro"><path class="planet-ring-arc-core" fill="none" stroke="' +
            escapeAttr(spec.fillColor) +
            '" stroke-width="' +
            coreSw +
            '" stroke-opacity="0.82" stroke-linecap="round" d="' +
            c.d +
            '"/></g>'
          );
        })
        .join('');
      const frontXml =
        '<g ' +
        buildDataAttrs(spec, 'front') +
        '>' +
        '<g class="planet-micro">' +
        '<path class="' +
        arcCls +
        ' planet-ring-arc-inner" fill="none" stroke="' +
        escapeAttr(arcHex) +
        '" stroke-width="' +
        innerSw +
        '" stroke-opacity="0.30" stroke-linecap="round"' +
        dashAttr +
        ' d="' +
        geo.innerRing.frontArc +
        '"/>' +
        '</g>' +
        '<path class="' +
        arcCls +
        ' planet-ring-arc-base" fill="none" stroke="' +
        escapeAttr(arcHex) +
        '" stroke-width="' +
        baseSw +
        '" stroke-opacity="0.40" stroke-linecap="round"' +
        dashAttr +
        ' d="' +
        geo.frontCenterArc +
        '"/>' +
        clumpsXml +
        '</g>';
      return { spec: spec, backXml: backXml, frontXml: frontXml };
    }

    if (geo.style === 'debris') {
      const debrisCls = spec.strokeColor ? 'planet-ring-custom' : 'planet-ring-debris';
      const debrisHex = spec.strokeColor || '#8C624A';
      const coreSw = fmt(Math.max(1.0, spec.strokeWidth * 0.92));
      const renderChunk = function (c) {
        return (
          '<path class="planet-ring-debris-rock" fill="' +
          escapeAttr(c.fill) +
          '" stroke="#231F1D" stroke-width="1.35" stroke-linecap="round" stroke-linejoin="round" d="' +
          c.d +
          '"/>'
        );
      };
      const buildHalfDebris = function (halfName, bandPath, centerArc, chunks) {
        const mainRocks = chunks
          .filter(function (c) {
            return !c.micro;
          })
          .map(renderChunk)
          .join('');
        const microRocks = chunks
          .filter(function (c) {
            return c.micro;
          })
          .map(renderChunk)
          .join('');
        return (
          '<g ' +
          buildDataAttrs(spec, halfName) +
          '>' +
          '<path class="planet-ring-band planet-ring-debris-dust" fill="' +
          escapeAttr(spec.fillColor) +
          '" fill-opacity="0.58" stroke="none" d="' +
          bandPath +
          '"/>' +
          '<path class="' +
          debrisCls +
          ' planet-ring-debris-core" fill="none" stroke="' +
          escapeAttr(debrisHex) +
          '" stroke-width="' +
          coreSw +
          '" stroke-opacity="0.78" stroke-linecap="round" stroke-dasharray="14 5 7 4" d="' +
          centerArc +
          '"/>' +
          mainRocks +
          '<g class="planet-micro">' +
          microRocks +
          '</g>' +
          '</g>'
        );
      };
      return {
        spec: spec,
        backXml: buildHalfDebris('back', geo.backBandPath, geo.backCenterArc, geo.backChunks),
        frontXml: buildHalfDebris('front', geo.frontBandPath, geo.frontCenterArc, geo.frontChunks),
      };
    }

    if (geo.style === 'dust') {
      const dustCls = spec.strokeColor ? 'planet-ring-custom' : 'planet-ring-dust';
      const dustHex = spec.strokeColor || '#8E6544';
      const coreSw = fmt(Math.max(0.95, spec.strokeWidth));
      const gossSw = fmt(Math.max(0.8, spec.strokeWidth * 0.65));
      const backXml =
        '<g ' +
        buildDataAttrs(spec, 'back') +
        '>' +
        '<path class="planet-ring-band planet-ring-dust-sheet" fill="' +
        escapeAttr(spec.fillColor) +
        '" fill-opacity="0.34" stroke="none" d="' +
        geo.backBandPath +
        '"/>' +
        '<path class="' +
        dustCls +
        ' planet-ring-dust-core" fill="none" stroke="' +
        escapeAttr(dustHex) +
        '" stroke-width="' +
        coreSw +
        '" stroke-opacity="0.76" stroke-linecap="round"' +
        dashAttr +
        ' d="' +
        geo.backCenterArc +
        '"/>' +
        '<g class="planet-micro">' +
        '<path class="' +
        dustCls +
        ' planet-ring-dust-gossamer" fill="none" stroke="' +
        escapeAttr(dustHex) +
        '" stroke-width="' +
        gossSw +
        '" stroke-opacity="0.34" stroke-linecap="round"' +
        dashAttr +
        ' d="' +
        geo.backGossamerArc +
        '"/>' +
        '</g>' +
        '</g>';
      const frontXml =
        '<g ' +
        buildDataAttrs(spec, 'front') +
        '>' +
        '<path class="planet-ring-band planet-ring-dust-sheet" fill="' +
        escapeAttr(spec.fillColor) +
        '" fill-opacity="0.38" stroke="none" d="' +
        geo.frontBandPath +
        '"/>' +
        '<path class="' +
        dustCls +
        ' planet-ring-dust-core" fill="none" stroke="' +
        escapeAttr(dustHex) +
        '" stroke-width="' +
        coreSw +
        '" stroke-opacity="0.80" stroke-linecap="round"' +
        dashAttr +
        ' d="' +
        geo.frontCenterArc +
        '"/>' +
        '<g class="planet-micro">' +
        '<path class="' +
        dustCls +
        ' planet-ring-dust-gossamer" fill="none" stroke="' +
        escapeAttr(dustHex) +
        '" stroke-width="' +
        gossSw +
        '" stroke-opacity="0.38" stroke-linecap="round"' +
        dashAttr +
        ' d="' +
        geo.frontGossamerArc +
        '"/>' +
        '</g>' +
        '</g>';
      return { spec: spec, backXml: backXml, frontXml: frontXml };
    }

    if (geo.style === 'cassini') {
      const innerSw = Number(Math.max(1.1, spec.strokeWidth * 0.82).toFixed(2));
      const gapSw = Number(clamp(geo.gapWidth * 0.72, 1.15, 1.9).toFixed(2));
      const aFill = spec.outerFillColor || shadeHex(spec.fillColor, 0.93);
      const outerStrokeAttr =
        ' fill="none" stroke="' +
        escapeAttr(strokeHex) +
        '" stroke-width="' +
        fmt(spec.strokeWidth) +
        '" stroke-linecap="round" stroke-linejoin="round"' +
        dashAttr;
      const innerStrokeAttr =
        ' fill="none" stroke="' +
        escapeAttr(strokeHex) +
        '" stroke-width="' +
        fmt(innerSw) +
        '" stroke-linecap="round" stroke-linejoin="round"' +
        dashAttr;
      const gapStrokeAttr =
        ' fill="none" stroke="#231F1D" stroke-width="' +
        fmt(gapSw) +
        '" stroke-linecap="round" stroke-linejoin="round"' +
        dashAttr;

      const backXml =
        '<g ' +
        buildDataAttrs(spec, 'back') +
        '>' +
        '<path class="planet-ring-band planet-ring-band-b" fill="' +
        escapeAttr(spec.fillColor) +
        '" fill-opacity="0.96" stroke="none" d="' +
        geo.backBBandPath +
        '"/>' +
        '<path class="planet-ring-band planet-ring-band-a" fill="' +
        escapeAttr(aFill) +
        '" fill-opacity="0.94" stroke="none" d="' +
        geo.backABandPath +
        '"/>' +
        '<g class="planet-micro">' +
        '<path class="planet-ring-sheen" fill="none" stroke="#FFFDF8" stroke-opacity="0.62" stroke-width="1.25" stroke-linecap="round" d="' +
        geo.backSheenArc +
        '"/>' +
        '</g>' +
        '<path class="planet-ring-gap"' +
        gapStrokeAttr +
        ' d="' +
        geo.backGapArc +
        '"/>' +
        '<path class="' +
        customStrokeCls +
        ' planet-ring-edge-outer"' +
        outerStrokeAttr +
        ' d="' +
        geo.backOuterArc +
        '"/>' +
        '<path class="' +
        customStrokeCls +
        ' planet-ring-edge-inner"' +
        innerStrokeAttr +
        ' d="' +
        geo.backInnerArc +
        '"/>' +
        '</g>';

      const frontXml =
        '<g ' +
        buildDataAttrs(spec, 'front') +
        '>' +
        '<path class="planet-ring-band planet-ring-band-b" fill="' +
        escapeAttr(spec.fillColor) +
        '" fill-opacity="0.96" stroke="none" d="' +
        geo.frontBBandPath +
        '"/>' +
        '<path class="planet-ring-band planet-ring-band-a" fill="' +
        escapeAttr(aFill) +
        '" fill-opacity="0.94" stroke="none" d="' +
        geo.frontABandPath +
        '"/>' +
        '<g class="planet-micro">' +
        '<path class="planet-ring-sheen" fill="none" stroke="#FFFDF8" stroke-opacity="0.66" stroke-width="1.25" stroke-linecap="round" d="' +
        geo.frontSheenArc +
        '"/>' +
        '</g>' +
        '<path class="planet-ring-gap"' +
        gapStrokeAttr +
        ' d="' +
        geo.frontGapArc +
        '"/>' +
        '<path class="' +
        customStrokeCls +
        ' planet-ring-edge-outer"' +
        outerStrokeAttr +
        ' d="' +
        geo.frontOuterArc +
        '"/>' +
        '<path class="' +
        customStrokeCls +
        ' planet-ring-edge-inner"' +
        innerStrokeAttr +
        ' d="' +
        geo.frontInnerArc +
        '"/>' +
        '</g>';

      return { spec: spec, backXml: backXml, frontXml: frontXml };
    }

    if (!geo.isBand) {
      const strokeStyleAttr =
        ' stroke="' +
        escapeAttr(strokeHex) +
        '" stroke-width="' +
        fmt(spec.strokeWidth) +
        '" stroke-linecap="round" stroke-linejoin="round"' +
        dashAttr;
      const backXml =
        '<g ' +
        buildDataAttrs(spec, 'back') +
        '>' +
        '<path class="' +
        customStrokeCls +
        '" fill="none"' +
        strokeStyleAttr +
        ' d="' +
        geo.backCenterArc +
        '"/>' +
        '</g>';
      const frontXml =
        '<g ' +
        buildDataAttrs(spec, 'front') +
        '>' +
        '<path class="' +
        customStrokeCls +
        '" fill="none"' +
        strokeStyleAttr +
        ' d="' +
        geo.frontCenterArc +
        '"/>' +
        '</g>';
      return { spec: spec, backXml: backXml, frontXml: frontXml };
    }

    const innerSw = Number(Math.max(1.1, spec.strokeWidth * 0.78).toFixed(2));
    const bandFillAttr =
      ' fill="' + escapeAttr(spec.fillColor) + '" fill-opacity="0.92" stroke="none"';
    const outerStrokeAttr =
      ' fill="none" stroke="' +
      escapeAttr(strokeHex) +
      '" stroke-width="' +
      fmt(spec.strokeWidth) +
      '" stroke-linecap="round" stroke-linejoin="round"' +
      dashAttr;
    const innerStrokeAttr =
      ' fill="none" stroke="' +
      escapeAttr(strokeHex) +
      '" stroke-width="' +
      fmt(innerSw) +
      '" stroke-linecap="round" stroke-linejoin="round"' +
      dashAttr;
    const showSheen = spec.bandWidth >= 5.5 && !spec.dashed;
    const sheenBack = showSheen
      ? '<g class="planet-micro"><path class="planet-ring-sheen" fill="none" stroke="#FFFDF8" stroke-opacity="0.58" stroke-width="1.3" stroke-linecap="round" d="' +
        geo.backCenterArc +
        '"/></g>'
      : '';
    const sheenFront = showSheen
      ? '<g class="planet-micro"><path class="planet-ring-sheen" fill="none" stroke="#FFFDF8" stroke-opacity="0.62" stroke-width="1.3" stroke-linecap="round" d="' +
        geo.frontCenterArc +
        '"/></g>'
      : '';

    const backXml =
      '<g ' +
      buildDataAttrs(spec, 'back') +
      '>' +
      '<path class="planet-ring-band"' +
      bandFillAttr +
      ' d="' +
      geo.backBandPath +
      '"/>' +
      sheenBack +
      '<path class="' +
      customStrokeCls +
      ' planet-ring-edge-outer"' +
      outerStrokeAttr +
      ' d="' +
      geo.backOuterArc +
      '"/>' +
      '<path class="' +
      customStrokeCls +
      ' planet-ring-edge-inner"' +
      innerStrokeAttr +
      ' d="' +
      geo.backInnerArc +
      '"/>' +
      '</g>';

    const frontXml =
      '<g ' +
      buildDataAttrs(spec, 'front') +
      '>' +
      '<path class="planet-ring-band"' +
      bandFillAttr +
      ' d="' +
      geo.frontBandPath +
      '"/>' +
      sheenFront +
      '<path class="' +
      customStrokeCls +
      ' planet-ring-edge-outer"' +
      outerStrokeAttr +
      ' d="' +
      geo.frontOuterArc +
      '"/>' +
      '<path class="' +
      customStrokeCls +
      ' planet-ring-edge-inner"' +
      innerStrokeAttr +
      ' d="' +
      geo.frontInnerArc +
      '"/>' +
      '</g>';

    return { spec: spec, backXml: backXml, frontXml: frontXml };
  }

  function readRingSpecFromSvg(svgEl, planetId) {
    if (!svgEl || typeof svgEl.querySelector !== 'function') {
      return getDefaultRingSpec(planetId);
    }
    const ringEl = svgEl.querySelector('.planet-ring-group');
    if (!ringEl) {
      const def = getDefaultRingSpec(planetId);
      def.enabled = false;
      return def;
    }
    const rawStyle = getAttr(ringEl, 'data-ring-style');
    const rawCx = getAttr(ringEl, 'data-ring-cx');
    const rawCy = getAttr(ringEl, 'data-ring-cy');
    const rawRx = getAttr(ringEl, 'data-ring-rx');
    const rawRy = getAttr(ringEl, 'data-ring-ry');
    const rawIncl = getAttr(ringEl, 'data-ring-inclination');
    const rawTilt = getAttr(ringEl, 'data-ring-tilt');
    const rawBand = getAttr(ringEl, 'data-ring-band-width');
    const rawSw = getAttr(ringEl, 'data-ring-stroke-width');
    const rawSc = getAttr(ringEl, 'data-ring-stroke-color');
    const rawFc = getAttr(ringEl, 'data-ring-fill-color');
    const rawOfc = getAttr(ringEl, 'data-ring-outer-fill-color');
    const rawOp = getAttr(ringEl, 'data-ring-opacity');
    const rawDash = getAttr(ringEl, 'data-ring-dashed');
    return normalizeRingSpec(
      {
        enabled: true,
        style: rawStyle !== null ? rawStyle : undefined,
        cx: rawCx !== null ? Number(rawCx) : undefined,
        cy: rawCy !== null ? Number(rawCy) : undefined,
        rx: rawRx !== null ? Number(rawRx) : undefined,
        ry: rawRy !== null ? Number(rawRy) : undefined,
        inclinationDeg: rawRy === null && rawIncl !== null ? Number(rawIncl) : undefined,
        tiltDeg: rawTilt !== null ? Number(rawTilt) : undefined,
        bandWidth: rawBand !== null ? Number(rawBand) : undefined,
        strokeWidth: rawSw !== null ? Number(rawSw) : undefined,
        strokeColor: rawSc !== null ? rawSc : undefined,
        fillColor: rawFc !== null ? rawFc : undefined,
        outerFillColor: rawOfc !== null ? rawOfc : undefined,
        opacity: rawOp !== null ? Number(rawOp) : undefined,
        dashed: rawDash === '1' || rawDash === 'true',
      },
      planetId
    );
  }

  function removeRingGroups(layerEl) {
    if (!layerEl) return;
    if (typeof layerEl.querySelectorAll === 'function') {
      const existing = Array.prototype.slice.call(layerEl.querySelectorAll('.planet-ring-group'));
      for (let i = 0; i < existing.length; i += 1) {
        if (existing[i].parentNode && typeof existing[i].parentNode.removeChild === 'function') {
          existing[i].parentNode.removeChild(existing[i]);
        }
      }
      return;
    }
    if (Array.isArray(layerEl.children)) {
      layerEl.children = layerEl.children.filter(function (ch) {
        const cls = String(getAttr(ch, 'class') || '');
        return cls.indexOf('planet-ring-group') === -1;
      });
    }
  }

  function insertXmlAtLayerStart(doc, layerEl, xmlMarkup) {
    if (!layerEl || !xmlMarkup) return;
    if (typeof DOMParser !== 'undefined' && doc && typeof doc.importNode === 'function') {
      const parsed = new DOMParser().parseFromString(
        '<svg xmlns="' + SVG_NS + '">' + xmlMarkup + '</svg>',
        'image/svg+xml'
      );
      if (parsed.getElementsByTagName('parsererror').length > 0) {
        throw new Error('Failed to parse ring SVG fragment');
      }
      const firstExisting = layerEl.firstChild || null;
      Array.prototype.slice.call(parsed.documentElement.childNodes).forEach(function (child) {
        const imported = doc.importNode(child, true);
        if (firstExisting && typeof layerEl.insertBefore === 'function') {
          layerEl.insertBefore(imported, firstExisting);
        } else {
          layerEl.appendChild(imported);
        }
      });
      return;
    }
    if (doc && typeof doc.createElementNS === 'function') {
      const holder = doc.createElementNS(SVG_NS, 'g');
      holder.innerHTML = xmlMarkup;
      const firstExisting = layerEl.firstChild || null;
      while (holder.firstChild) {
        if (firstExisting && typeof layerEl.insertBefore === 'function') {
          layerEl.insertBefore(holder.firstChild, firstExisting);
        } else {
          layerEl.appendChild(holder.firstChild);
        }
      }
      return;
    }
    if (typeof layerEl.setRingXml === 'function') {
      layerEl.setRingXml(xmlMarkup);
    }
  }

  function mergeRingPatch(currentSpec, patch) {
    const merged = cloneSpec(currentSpec);
    if (!patch || typeof patch !== 'object') return merged;
    if (
      (Object.prototype.hasOwnProperty.call(patch, 'radius') ||
        Object.prototype.hasOwnProperty.call(patch, 'rx')) &&
      !Object.prototype.hasOwnProperty.call(patch, 'ry')
    ) {
      delete merged.ry;
    }
    if (
      Object.prototype.hasOwnProperty.call(patch, 'inclinationDeg') &&
      !Object.prototype.hasOwnProperty.call(patch, 'ry')
    ) {
      delete merged.ry;
    }
    if (
      Object.prototype.hasOwnProperty.call(patch, 'ry') &&
      !Object.prototype.hasOwnProperty.call(patch, 'inclinationDeg')
    ) {
      delete merged.inclinationDeg;
    }
    Object.assign(merged, patch);
    return merged;
  }

  function applyRingToSvg(svgEl, partialOrFullSpec, planetId) {
    if (!svgEl || typeof svgEl.querySelector !== 'function') return null;
    const current = readRingSpecFromSvg(svgEl, planetId);
    const merged = mergeRingPatch(current, partialOrFullSpec);
    const compiled = compileRingMarkup(merged, planetId);
    const backLayer = svgEl.querySelector('#layer-ring-back');
    const frontLayer = svgEl.querySelector('#layer-ring-front');
    removeRingGroups(backLayer);
    removeRingGroups(frontLayer);
    const doc = svgEl.ownerDocument || (typeof document !== 'undefined' ? document : null);
    if (compiled.spec.enabled) {
      insertXmlAtLayerStart(doc, backLayer, compiled.backXml);
      insertXmlAtLayerStart(doc, frontLayer, compiled.frontXml);
    }
    return compiled.spec;
  }

  return {
    RING_STYLES: RING_STYLES,
    DEFAULT_RING_PRESETS: DEFAULT_RING_PRESETS,
    getDefaultRingSpec: getDefaultRingSpec,
    normalizeRingSpec: normalizeRingSpec,
    computeRingGeometry: computeRingGeometry,
    compileRingMarkup: compileRingMarkup,
    readRingSpecFromSvg: readRingSpecFromSvg,
    applyRingToSvg: applyRingToSvg,
  };
});

(function (root, factory) {
  'use strict';
  const pack = factory();
  if (typeof module === 'object' && module.exports) {
    module.exports = pack;
  }
  if (root) {
    root.SolarPlanetPacks = root.SolarPlanetPacks || {};
    root.SolarPlanetPacks[pack.planet] = pack;
  }
})(typeof globalThis !== 'undefined' ? globalThis : this, function () {
  'use strict';
  return {
    planet: 'sun',
    primary: 'sun/flare',
    alt: 'sun/diamond-eclipse',
    expressions: {
      'sun/flare': {
        id: 'sun/flare',
        planet: 'sun',
        label: 'Halo CME Solar Storm',
        labelVi: 'Bão Mặt Trời Halo CME',
        astronomyNote: 'Bão nhật hoa toàn vòng (Halo CME) phóng sóng xung kích plasma nóng rực mở rộng 360° ra khắp Hệ Mặt Trời',
        backMarkup:
          '<g class="sun-corona-glow">' +
          '<path class="sun-cme-halo-outer" fill="none" stroke="#FF9F1C" stroke-width="14" stroke-opacity="0.44" stroke-linecap="round" stroke-linejoin="round" d="M 81.94 60.44 C 92.26 57.17, 107.74 57.17, 118.06 60.44 C 121.50 57.43, 124.51 54.94, 127.09 55.45 C 134.40 62.16, 147.30 77.64, 147.30 101.72 C 147.30 125.46, 126.14 144.72, 100.00 144.72 C 73.86 144.72, 52.70 125.46, 52.70 101.72 C 52.70 77.64, 65.60 62.16, 72.91 55.45 C 75.49 54.94, 78.50 57.43, 81.94 60.44 Z"/>' +
          '<path class="sun-cme-halo-inner" fill="none" stroke="#FFE066" stroke-width="7.5" stroke-opacity="0.78" stroke-linecap="round" stroke-linejoin="round" d="M 81.94 60.44 C 92.26 57.17, 107.74 57.17, 118.06 60.44 C 121.50 57.43, 124.51 54.94, 127.09 55.45 C 134.40 62.16, 147.30 77.64, 147.30 101.72 C 147.30 125.46, 126.14 144.72, 100.00 144.72 C 73.86 144.72, 52.70 125.46, 52.70 101.72 C 52.70 77.64, 65.60 62.16, 72.91 55.45 C 75.49 54.94, 78.50 57.43, 81.94 60.44 Z"/>' +
          '</g>' +
          '<g class="sun-flare-ribbon">' +
          '<path class="sun-cme-wave-inner" fill="none" stroke="#FF6B2B" stroke-width="3.2" stroke-opacity="0.92" stroke-linecap="round" d="M 117.98 15.39 A 86.5 86.5 0 0 1 164.28 42.12"/>' +
          '<path class="sun-cme-wave-inner" fill="none" stroke="#FF6B2B" stroke-width="3.2" stroke-opacity="0.92" stroke-linecap="round" d="M 184.61 117.98 A 86.5 86.5 0 0 1 157.88 164.28"/>' +
          '<path class="sun-cme-wave-inner" fill="none" stroke="#FF6B2B" stroke-width="3.2" stroke-opacity="0.92" stroke-linecap="round" d="M 82.02 184.61 A 86.5 86.5 0 0 1 35.72 157.88"/>' +
          '<path class="sun-cme-wave-inner" fill="none" stroke="#FF6B2B" stroke-width="3.2" stroke-opacity="0.92" stroke-linecap="round" d="M 15.39 82.02 A 86.5 86.5 0 0 1 42.12 35.72"/>' +
          '<path class="sun-cme-wave-outer" fill="none" stroke="#FFB703" stroke-width="2.2" stroke-opacity="0.86" stroke-linecap="round" d="M 125.50 11.08 A 92.5 92.5 0 0 1 165.41 34.59"/>' +
          '<path class="sun-cme-wave-outer" fill="none" stroke="#FFB703" stroke-width="2.2" stroke-opacity="0.86" stroke-linecap="round" d="M 188.92 125.50 A 92.5 92.5 0 0 1 165.41 165.41"/>' +
          '<path class="sun-cme-wave-outer" fill="none" stroke="#FFB703" stroke-width="2.2" stroke-opacity="0.86" stroke-linecap="round" d="M 74.50 188.92 A 92.5 92.5 0 0 1 34.59 165.41"/>' +
          '<path class="sun-cme-wave-outer" fill="none" stroke="#FFB703" stroke-width="2.2" stroke-opacity="0.86" stroke-linecap="round" d="M 11.08 74.50 A 92.5 92.5 0 0 1 34.59 34.59"/>' +
          '<path class="char-outer-stroke char-micro" fill="none" stroke="#231F1D" stroke-width="1.6" stroke-opacity="0.56" stroke-linecap="round" d="M 134.40 10.38 A 96 96 0 0 1 160.41 25.39"/>' +
          '<path class="char-outer-stroke char-micro" fill="none" stroke="#231F1D" stroke-width="1.6" stroke-opacity="0.56" stroke-linecap="round" d="M 189.62 134.40 A 96 96 0 0 1 174.61 160.41"/>' +
          '<path class="char-outer-stroke char-micro" fill="none" stroke="#231F1D" stroke-width="1.6" stroke-opacity="0.56" stroke-linecap="round" d="M 65.60 189.62 A 96 96 0 0 1 39.59 174.61"/>' +
          '<path class="char-outer-stroke char-micro" fill="none" stroke="#231F1D" stroke-width="1.6" stroke-opacity="0.56" stroke-linecap="round" d="M 10.38 65.60 A 96 96 0 0 1 25.39 39.59"/>' +
          '<circle class="sun-cme-spark" cx="174.5" cy="30.5" r="2.3" fill="#FF6B2B" stroke="none"/>' +
          '<circle class="sun-cme-spark char-micro" cx="180.5" cy="39.5" r="1.6" fill="#FFD166" stroke="none"/>' +
          '<circle class="sun-cme-spark" cx="25.5" cy="169.5" r="2.3" fill="#FF6B2B" stroke="none"/>' +
          '<circle class="sun-cme-spark char-micro" cx="19.5" cy="160.5" r="1.6" fill="#FFD166" stroke="none"/>' +
          '<circle class="sun-cme-spark" cx="62.0" cy="15.5" r="1.9" fill="#FFD166" stroke="none"/>' +
          '<circle class="sun-cme-spark" cx="138.0" cy="184.5" r="2.0" fill="#FF6B2B" stroke="none"/>' +
          '</g>',
        surfaceMarkup:
          '<path class="sun-cme-rim" fill="none" stroke="#FF6B2B" stroke-width="11" stroke-opacity="0.26" stroke-linecap="round" stroke-linejoin="round" d="M 81.94 60.44 C 92.26 57.17, 107.74 57.17, 118.06 60.44 C 121.50 57.43, 124.51 54.94, 127.09 55.45 C 134.40 62.16, 147.30 77.64, 147.30 101.72 C 147.30 125.46, 126.14 144.72, 100.00 144.72 C 73.86 144.72, 52.70 125.46, 52.70 101.72 C 52.70 77.64, 65.60 62.16, 72.91 55.45 C 75.49 54.94, 78.50 57.43, 81.94 60.44 Z"/>' +
          '<ellipse class="sun-cme-core" cx="100" cy="90" rx="28" ry="16" fill="#FFF3B8" fill-opacity="0.34" stroke="none"/>',
        coreMarkup:
          '<ellipse class="face-blush face-micro" cx="-25.5" cy="4.4" rx="4.2" ry="2.4" fill="#F28B7D" fill-opacity="0.48"/>' +
          '<ellipse class="face-blush face-micro" cx="25.5" cy="4.4" rx="4.2" ry="2.4" fill="#F28B7D" fill-opacity="0.48"/>' +
          '<path class="face-detail-stroke" fill="none" stroke="#231F1D" stroke-width="2.1" stroke-linecap="round" d="M -24.6 -9.0 Q -18.2 -10.2, -11.8 -5.8"/>' +
          '<path class="face-detail-stroke" fill="none" stroke="#231F1D" stroke-width="2.1" stroke-linecap="round" d="M 11.8 -5.8 Q 18.2 -10.2, 24.6 -9.0"/>' +
          '<g class="eye-group eye-left" data-eye-cx="-18" data-eye-cy="-0.5" data-blinkable="true" data-gaze-range="1.8">' +
          '<path class="face-ink" fill="#231F1D" stroke="none" d="M -23.4 -4.6 C -19.2 -2.6, -15.2 -1.8, -12.2 -2.2 C -12.4 2.6, -15.6 4.8, -18.8 4.4 C -22.0 4.0, -23.6 0.6, -23.4 -4.6 Z"/>' +
          '<path class="face-stroke" fill="none" stroke="#231F1D" stroke-width="2.6" stroke-linecap="round" d="M -24.6 -5.0 C -20.2 -3.0, -15.6 -2.0, -11.4 -2.4"/>' +
          '<circle class="face-highlight" cx="-19.4" cy="-0.3" r="1.65" fill="#FFFDF8"/>' +
          '<circle class="face-highlight face-micro" cx="-16.0" cy="1.8" r="0.85" fill="#FFFDF8"/>' +
          '</g>' +
          '<g class="eye-group eye-right" data-eye-cx="18" data-eye-cy="-1.0" data-blinkable="false" data-gaze-range="0">' +
          '<path class="face-stroke" fill="none" stroke="#231F1D" stroke-width="2.8" stroke-linecap="round" stroke-linejoin="round" d="M 22.8 -5.6 L 13.4 -1.0 L 22.8 3.6"/>' +
          '</g>' +
          '<g class="mouth-group" data-mouth-cy="6.5">' +
          '<path class="face-mouth-interior" fill="#3A1F1D" stroke="none" d="M -9.2 2.2 C -6.6 5.0, -2.4 4.8, 0 2.0 C 2.4 4.8, 6.6 5.0, 9.2 2.2 C 8.6 9.2, 4.6 11.8, 0 11.8 C -4.6 11.8, -8.6 9.2, -9.2 2.2 Z"/>' +
          '<path class="face-tongue" fill="#F27B72" stroke="none" d="M -5.4 8.2 C -3.4 5.8, 3.4 5.8, 5.4 8.2 C 3.8 10.2, 1.8 10.8, 0 10.8 C -1.8 10.8, -3.8 10.2, -5.4 8.2 Z"/>' +
          '<path class="face-teeth face-micro" fill="#FFFDF8" stroke="none" d="M -6.2 3.8 L -4.3 6.6 L -2.5 3.8 Z"/>' +
          '<path class="face-stroke" fill="none" stroke="#231F1D" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round" d="M -9.2 2.2 C -6.6 5.0, -2.4 4.8, 0 2.0 C 2.4 4.8, 6.6 5.0, 9.2 2.2 C 8.6 9.2, 4.6 11.8, 0 11.8 C -4.6 11.8, -8.6 9.2, -9.2 2.2 Z"/>' +
          '</g>',
        overlayMarkup: '',
        badgeMarkup: '',
      },
      'sun/diamond-eclipse': {
        id: 'sun/diamond-eclipse',
        planet: 'sun',
        label: 'Diamond Ring Eclipse',
        labelVi: 'Nhật Thực Nhẫn Kim Cương',
        astronomyNote: 'Khoảnh khắc nhật thực toàn phần khi Mặt Trăng che tối đĩa Mặt Trời, để lộ vành nhật hoa sáng rực cùng điểm lóe Nhẫn Kim Cương',
        backMarkup:
          '<g class="sun-corona-glow">' +
          '<path class="sun-eclipse-corona-mid" fill="none" stroke="#FFD166" stroke-width="14.5" stroke-opacity="0.56" stroke-linecap="round" stroke-linejoin="round" d="M 81.94 60.44 C 92.26 57.17, 107.74 57.17, 118.06 60.44 C 121.50 57.43, 124.51 54.94, 127.09 55.45 C 134.40 62.16, 147.30 77.64, 147.30 101.72 C 147.30 125.46, 126.14 144.72, 100.00 144.72 C 73.86 144.72, 52.70 125.46, 52.70 101.72 C 52.70 77.64, 65.60 62.16, 72.91 55.45 C 75.49 54.94, 78.50 57.43, 81.94 60.44 Z"/>' +
          '<path class="sun-eclipse-corona-ring" fill="none" stroke="#FFFDF5" stroke-width="8.5" stroke-opacity="0.98" stroke-linecap="round" stroke-linejoin="round" d="M 81.94 60.44 C 92.26 57.17, 107.74 57.17, 118.06 60.44 C 121.50 57.43, 124.51 54.94, 127.09 55.45 C 134.40 62.16, 147.30 77.64, 147.30 101.72 C 147.30 125.46, 126.14 144.72, 100.00 144.72 C 73.86 144.72, 52.70 125.46, 52.70 101.72 C 52.70 77.64, 65.60 62.16, 72.91 55.45 C 75.49 54.94, 78.50 57.43, 81.94 60.44 Z"/>' +
          '</g>',
        surfaceMarkup:
          '<path class="sun-eclipse-disk" fill="#2B2433" fill-opacity="0.96" stroke="none" d="M 46 50 L 154 50 L 154 152 L 46 152 Z"/>' +
          '<path class="sun-eclipse-umbra" fill="#1D1824" fill-opacity="0.58" stroke="none" d="M 50 74 C 60 112, 86 132, 134 134 L 154 152 L 46 152 Z"/>' +
          '<path class="sun-eclipse-bleed" fill="#FFE89E" fill-opacity="0.34" stroke="none" d="M 118 54 L 152 54 L 152 108 C 145 90, 135 74, 118 62 Z"/>',
        coreMarkup:
          '<ellipse class="sun-eclipse-blush face-micro" cx="-25.5" cy="5.2" rx="4.6" ry="2.6" fill="#F7B14A" fill-opacity="0.40" stroke="none"/>' +
          '<ellipse class="sun-eclipse-blush face-micro" cx="25.5" cy="5.2" rx="4.6" ry="2.6" fill="#F7B14A" fill-opacity="0.40" stroke="none"/>' +
          '<path class="sun-eclipse-brow face-micro" fill="none" stroke="#FDE68A" stroke-width="2.0" stroke-linecap="round" stroke-opacity="0.82" d="M -23.4 -11.4 Q -18.0 -14.6, -12.6 -11.4"/>' +
          '<path class="sun-eclipse-brow face-micro" fill="none" stroke="#FDE68A" stroke-width="2.0" stroke-linecap="round" stroke-opacity="0.82" d="M 12.6 -11.4 Q 18.0 -14.6, 23.4 -11.4"/>' +
          '<g class="eye-group eye-left" data-eye-cx="-18.0" data-eye-cy="-1.6" data-blinkable="true" data-gaze-range="2.4">' +
          '<ellipse class="sun-eclipse-eye" cx="-18.0" cy="-1.6" rx="7.6" ry="8.2" fill="#FDE68A" fill-opacity="0.32" stroke="none"/>' +
          '<ellipse class="sun-eclipse-eye" cx="-18.0" cy="-1.6" rx="5.1" ry="5.8" fill="#FFFDF5" stroke="none"/>' +
          '<path class="sun-eclipse-eye face-micro" fill="#FDE68A" fill-opacity="0.58" stroke="none" d="M -22.0 0.5 C -20.3 4.0, -15.7 4.0, -14.0 0.5 C -15.7 2.5, -20.3 2.5, -22.0 0.5 Z"/>' +
          '</g>' +
          '<g class="eye-group eye-right" data-eye-cx="18.0" data-eye-cy="-1.6" data-blinkable="true" data-gaze-range="2.4">' +
          '<ellipse class="sun-eclipse-eye" cx="18.0" cy="-1.6" rx="7.6" ry="8.2" fill="#FDE68A" fill-opacity="0.32" stroke="none"/>' +
          '<ellipse class="sun-eclipse-eye" cx="18.0" cy="-1.6" rx="5.1" ry="5.8" fill="#FFFDF5" stroke="none"/>' +
          '<path class="sun-eclipse-eye face-micro" fill="#FDE68A" fill-opacity="0.58" stroke="none" d="M 14.0 0.5 C 15.7 4.0, 20.3 4.0, 22.0 0.5 C 20.3 2.5, 15.7 2.5, 14.0 0.5 Z"/>' +
          '</g>' +
          '<g class="mouth-group" data-mouth-cy="5.2">' +
          '<path class="sun-eclipse-mouth" fill="none" stroke="#FDE68A" stroke-width="4.8" stroke-opacity="0.28" stroke-linecap="round" stroke-linejoin="round" d="M -7.8 3.0 C -6.8 7.9, -1.3 7.9, 0 3.6 C 1.3 7.9, 6.8 7.9, 7.8 3.0"/>' +
          '<path class="sun-eclipse-mouth" fill="none" stroke="#FFF6CC" stroke-width="3.0" stroke-linecap="round" stroke-linejoin="round" d="M -7.8 3.0 C -6.8 7.9, -1.3 7.9, 0 3.6 C 1.3 7.9, 6.8 7.9, 7.8 3.0"/>' +
          '</g>',
        overlayMarkup:
          '<path class="sun-diamond-rim-accent" fill="none" stroke="#F59E0B" stroke-width="4.0" stroke-opacity="0.62" stroke-linecap="round" d="M 128.94 57.23 C 135.17 63.48, 143.83 74.91, 146.49 91.47"/>' +
          '<path class="sun-diamond-rim" fill="none" stroke="#FFFDF5" stroke-width="2.2" stroke-linecap="round" d="M 128.94 57.23 C 135.17 63.48, 143.83 74.91, 146.49 91.47"/>' +
          '<g class="sun-spot-pulse">' +
          '<circle class="sun-diamond-aura" cx="138.7" cy="69.8" r="12.5" fill="#FDE68A" fill-opacity="0.45" stroke="none"/>' +
          '<path class="sun-diamond-ray-halo" fill="none" stroke="#E5890A" stroke-width="3.8" stroke-opacity="0.78" stroke-linecap="round" d="M 129.05 77.75 L 152.59 58.35"/>' +
          '<path class="sun-diamond-ray-halo" fill="none" stroke="#E5890A" stroke-width="2.9" stroke-opacity="0.72" stroke-linecap="round" d="M 128.21 65.88 L 149.19 73.72"/>' +
          '<path class="sun-diamond-ray-halo" fill="none" stroke="#E5890A" stroke-width="2.9" stroke-opacity="0.72" stroke-linecap="round" d="M 136.85 58.75 L 140.55 80.85"/>' +
          '<path class="sun-diamond-ray-core" fill="none" stroke="#FFFDF8" stroke-width="2.0" stroke-linecap="round" d="M 129.05 77.75 L 152.59 58.35"/>' +
          '<path class="sun-diamond-ray-core" fill="none" stroke="#FFFDF8" stroke-width="1.5" stroke-linecap="round" d="M 128.21 65.88 L 149.19 73.72"/>' +
          '<path class="sun-diamond-ray-core" fill="none" stroke="#FFFDF8" stroke-width="1.5" stroke-linecap="round" d="M 136.85 58.75 L 140.55 80.85"/>' +
          '<circle class="sun-diamond-core" cx="138.7" cy="69.8" r="5.2" fill="#FFFDF8" stroke="#E5890A" stroke-width="2.1"/>' +
          '</g>',
        badgeMarkup: '',
      },
    },
  };
});

(function (root, factory) {
  'use strict';
  const pack = factory();
  if (typeof module === 'object' && module.exports) {
    module.exports = pack;
  }
  if (root) {
    root.SolarPlanetPacks = root.SolarPlanetPacks || {};
    root.SolarPlanetPacks[pack.planet] = pack;
  }
})(typeof globalThis !== 'undefined' ? globalThis : this, function () {
  'use strict';
  return {
    planet: 'mercury',
    primary: 'mercury/baked-freeze',
    alt: 'mercury/speed-orbit',
    expressions: {
      'mercury/baked-freeze': {
        id: 'mercury/baked-freeze',
        planet: 'mercury',
        label: 'Baked & Frozen',
        labelVi: 'Nửa Nướng Nửa Băng',
        astronomyNote: 'Ngày +430°C nướng cháy cạnh Mặt Trời, đêm −180°C đóng băng vì không có khí quyển giữ nhiệt',
        backMarkup: '',
        surfaceMarkup:
          '<path class="mercury-day-heat" fill="#FF6437" fill-opacity="0.46" stroke="none" d="M 102 40 C 102 54, 96 66, 96 80 S 103 106, 103 120 S 98 146, 98 160 L 36 160 L 36 40 Z"/>' +
          '<path class="mercury-day-scorch" fill="#FF471A" fill-opacity="0.20" stroke="none" d="M 65 44 C 57 62, 54 84, 55 104 C 56 124, 63 142, 74 156 L 36 156 L 36 44 Z"/>' +
          '<path class="mercury-night-cool-under" fill="#58B8FF" fill-opacity="0.34" stroke="none" d="M 102 40 C 102 54, 96 66, 96 80 S 103 106, 103 120 S 98 146, 98 160 L 164 160 L 164 40 Z"/>' +
          '<path class="mercury-night-frost" fill="#8FD8FA" fill-opacity="0.54" stroke="none" d="M 102 40 C 102 54, 96 66, 96 80 S 103 106, 103 120 S 98 146, 98 160 L 164 160 L 164 40 Z"/>' +
          '<path class="mercury-frost-sheen" fill="#E6F8FF" fill-opacity="0.36" stroke="none" d="M 102 40 C 122 44, 140 54, 152 72 L 162 72 L 162 40 Z"/>' +
          '<g class="mercury-frost-accents char-micro" fill="none" stroke="#F4FBFF" stroke-opacity="0.92" stroke-width="1.8" stroke-linecap="round">' +
          '<path d="M 132 64 L 132 71"/>' +
          '<path d="M 129.0 65.8 L 135.0 69.2"/>' +
          '<path d="M 129.0 69.2 L 135.0 65.8"/>' +
          '</g>' +
          '<circle class="mercury-frost-glint char-micro" cx="122" cy="76" r="1.5" fill="#FFFDF8" fill-opacity="0.90" stroke="none"/>' +
          '<circle class="mercury-frost-glint char-micro" cx="143" cy="95" r="1.6" fill="#FFFDF8" fill-opacity="0.88" stroke="none"/>' +
          '<circle class="mercury-frost-glint char-micro" cx="136" cy="109" r="1.35" fill="#FFFDF8" fill-opacity="0.84" stroke="none"/>',
        coreMarkup:
          '<ellipse class="face-blush face-micro" cx="-25.5" cy="4.6" rx="4.2" ry="2.4" fill="#FF4824" fill-opacity="0.36"/>' +
          '<ellipse class="face-blush face-micro" cx="25.5" cy="4.6" rx="4.2" ry="2.4" fill="#E8F9FF" fill-opacity="0.62"/>' +
          '<path class="face-detail-stroke" fill="none" stroke="#231F1D" stroke-width="2.0" stroke-linecap="round" d="M -23.5 -9.8 Q -18.0 -9.4, -13.2 -6.6"/>' +
          '<g class="eye-group eye-left" data-eye-cx="-18" data-eye-cy="-1.4" data-blinkable="false" data-gaze-range="0">' +
          '<path class="face-stroke" fill="none" stroke="#231F1D" stroke-width="2.8" stroke-linecap="round" stroke-linejoin="round" d="M -23.0 -5.4 L -13.2 -1.4 L -23.0 2.6"/>' +
          '</g>' +
          '<g class="face-sweat-group">' +
          '<path class="face-sweat" fill="#8AD4FA" stroke="#231F1D" stroke-width="2.0" stroke-linecap="round" stroke-linejoin="round" d="M -28.6 -15.4 C -30.2 -12.2, -31.8 -10.0, -31.8 -8.0 C -31.8 -6.0, -30.4 -4.6, -28.6 -4.6 C -26.8 -4.6, -25.4 -6.0, -25.4 -8.0 C -25.4 -10.0, -27.0 -12.2, -28.6 -15.4 Z"/>' +
          '<circle class="face-highlight face-micro" cx="-29.7" cy="-8.2" r="0.95" fill="#FFFDF8"/>' +
          '</g>' +
          '<path class="face-detail-stroke" fill="none" stroke="#231F1D" stroke-width="2.0" stroke-linecap="round" d="M 12.2 -10.8 Q 18.0 -13.4, 23.8 -10.4"/>' +
          '<circle class="face-sclera" cx="18.0" cy="-1.8" r="6.3" fill="#FFFDF8" stroke="#231F1D" stroke-width="2.5"/>' +
          '<g class="eye-group eye-right" data-eye-cx="18.0" data-eye-cy="-1.8" data-blinkable="false" data-gaze-range="2.0">' +
          '<circle class="face-ink" cx="18.0" cy="-1.8" r="2.2" fill="#231F1D"/>' +
          '<circle class="face-highlight face-micro" cx="16.9" cy="-2.8" r="0.85" fill="#FFFDF8"/>' +
          '</g>' +
          '<g class="mouth-group" data-mouth-cy="7.0">' +
          '<path class="face-stroke" fill="none" stroke="#231F1D" stroke-width="2.7" stroke-linecap="round" stroke-linejoin="round" d="M -11.4 7.0 C -9.0 3.6, -6.4 3.6, -4.0 7.0 S 1.0 10.4, 3.4 7.0 S 8.4 3.6, 10.8 7.0"/>' +
          '</g>',
        overlayMarkup:
          '<g class="mercury-heat-shimmer">' +
          '<path class="mercury-heat-wave char-micro" fill="none" stroke="#F26430" stroke-width="2.1" stroke-linecap="round" d="M 32.8 84.0 C 29.8 80.2, 35.8 76.2, 32.8 72.4 C 29.8 68.6, 35.8 64.6, 32.8 60.8"/>' +
          '<path class="mercury-heat-wave char-micro" fill="none" stroke="#F26430" stroke-width="2.1" stroke-linecap="round" d="M 40.4 79.0 C 37.8 75.6, 43.0 72.0, 40.4 68.6 C 37.8 65.2, 43.0 61.8, 40.4 58.4"/>' +
          '<circle class="mercury-heat-spark char-micro" cx="36.2" cy="54.5" r="1.5" fill="#FF8C42" stroke="none"/>' +
          '</g>' +
          '<g class="mercury-frost-aura">' +
          '<g class="mercury-snowflake-charm">' +
          '<circle cx="168.0" cy="96.0" r="7.4" fill="#CBEBFF" fill-opacity="0.30" stroke="none"/>' +
          '<path fill="none" stroke="#3BA6F2" stroke-width="2.1" stroke-linecap="round" d="M 168.00 103.00 L 168.00 89.00"/>' +
          '<path fill="none" stroke="#3BA6F2" stroke-width="2.1" stroke-linecap="round" d="M 161.94 99.50 L 174.06 92.50"/>' +
          '<path fill="none" stroke="#3BA6F2" stroke-width="2.1" stroke-linecap="round" d="M 161.94 92.50 L 174.06 99.50"/>' +
          '<path class="char-micro" fill="none" stroke="#3BA6F2" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round" d="M 166.19 90.28 L 168.00 91.70 L 169.81 90.28"/>' +
          '<path class="char-micro" fill="none" stroke="#3BA6F2" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round" d="M 172.04 91.57 L 171.72 93.85 L 173.86 94.71"/>' +
          '<path class="char-micro" fill="none" stroke="#3BA6F2" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round" d="M 173.86 97.29 L 171.72 98.15 L 172.04 100.43"/>' +
          '<path class="char-micro" fill="none" stroke="#3BA6F2" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round" d="M 169.81 101.72 L 168.00 100.30 L 166.19 101.72"/>' +
          '<path class="char-micro" fill="none" stroke="#3BA6F2" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round" d="M 163.96 100.43 L 164.28 98.15 L 162.14 97.29"/>' +
          '<path class="char-micro" fill="none" stroke="#3BA6F2" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round" d="M 162.14 94.71 L 164.28 93.85 L 163.96 91.57"/>' +
          '<circle cx="168.0" cy="96.0" r="1.9" fill="#E8F7FF" stroke="#3BA6F2" stroke-width="1.5"/>' +
          '</g>' +
          '<g class="mercury-frost-glint char-micro" fill="none" stroke="#5BC0FF" stroke-width="1.6" stroke-linecap="round">' +
          '<path d="M 164.00 122.80 L 164.00 115.20"/>' +
          '<path d="M 160.71 120.90 L 167.29 117.10"/>' +
          '<path d="M 160.71 117.10 L 167.29 120.90"/>' +
          '</g>' +
          '<circle class="mercury-frost-fleck char-micro" cx="174.0" cy="111.0" r="1.5" fill="#7BD4FF" stroke="none"/>' +
          '<circle class="mercury-frost-fleck char-micro" cx="158.0" cy="126.0" r="1.3" fill="#7BD4FF" stroke="none"/>' +
          '<path class="char-outer-stroke char-micro" fill="none" stroke="#231F1D" stroke-width="1.8" stroke-linecap="round" d="M 159.4 74.2 C 161.8 76.8, 162.8 79.8, 162.4 82.8"/>' +
          '<path class="char-outer-stroke char-micro" fill="none" stroke="#231F1D" stroke-width="1.8" stroke-linecap="round" d="M 160.8 129.0 C 160.2 131.6, 159.2 133.8, 157.8 135.8"/>' +
          '</g>',
        badgeMarkup: '',
      },
      'mercury/speed-orbit': {
        id: 'mercury/speed-orbit',
        planet: 'mercury',
        label: '88-Day Speed Orbit',
        labelVi: 'Quỹ Đạo Siêu Tốc 88 Ngày',
        astronomyNote: 'Sao Thủy lao nhanh nhất hệ (47,4 km/s) chỉ mất 88 ngày hết một vòng quỹ đạo tiến động quanh Mặt Trời',
        backMarkup:
          '<g class="mercury-speed-lines">' +
          '<path class="mercury-rosette-arc char-micro" fill="none" stroke="#FFA62B" stroke-opacity="0.72" stroke-width="1.8" stroke-linecap="round" d="M 55.78 53.35 A 83 26 33 0 0 34.37 76.72"/>' +
          '<path class="mercury-rosette-arc char-micro" fill="none" stroke="#FFA62B" stroke-opacity="0.72" stroke-width="1.8" stroke-linecap="round" d="M 170.58 138.25 A 83 26 33 0 1 153.20 152.05"/>' +
          '<circle class="mercury-orbit-dust char-micro" cx="21.5" cy="65.5" r="1.7" fill="#FFB636" stroke="none"/>' +
          '<circle class="mercury-orbit-dust char-micro" cx="19.0" cy="79.0" r="1.4" fill="#FFE066" stroke="none"/>' +
          '<circle class="mercury-orbit-dust char-micro" cx="26.5" cy="86.5" r="1.6" fill="#FFB636" stroke="none"/>' +
          '<circle class="mercury-orbit-dust char-micro" cx="34.5" cy="60.0" r="1.3" fill="#FFE066" stroke="none"/>' +
          '</g>',
        surfaceMarkup: '',
        coreMarkup:
          '<ellipse class="face-blush face-micro" cx="-25.5" cy="4.6" rx="4.2" ry="2.4" fill="#F28B7D" fill-opacity="0.48" stroke="none"/>' +
          '<ellipse class="face-blush face-micro" cx="25.5" cy="4.6" rx="4.2" ry="2.4" fill="#F28B7D" fill-opacity="0.48" stroke="none"/>' +
          '<g class="eye-group eye-left" data-eye-cx="-18" data-eye-cy="-1.5" data-blinkable="false" data-gaze-range="0">' +
          '<path class="face-stroke" fill="none" stroke="#231F1D" stroke-width="2.7" stroke-linecap="round" stroke-linejoin="round" d="M -22.5 -5.4 Q -17.8 -3.4, -13.5 -1.5 Q -17.8 0.4, -22.5 2.4"/>' +
          '</g>' +
          '<g class="eye-group eye-right" data-eye-cx="18" data-eye-cy="-1.5" data-blinkable="false" data-gaze-range="0">' +
          '<path class="face-stroke" fill="none" stroke="#231F1D" stroke-width="2.7" stroke-linecap="round" stroke-linejoin="round" d="M 22.5 -5.4 Q 17.8 -3.4, 13.5 -1.5 Q 17.8 0.4, 22.5 2.4"/>' +
          '</g>' +
          '<g class="mouth-group" data-mouth-cy="4.4">' +
          '<path class="face-stroke" fill="none" stroke="#231F1D" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round" d="M -7.4 2.2 C -6.6 6.4, -1.4 6.6, 0 2.6 C 1.4 6.6, 6.6 6.4, 7.4 2.2"/>' +
          '</g>',
        overlayMarkup:
          '<g class="mercury-speed-lines">' +
          '<path class="mercury-rosette-arc char-micro" fill="none" stroke="#FFE066" stroke-width="1.6" stroke-linecap="round" d="M 115.98 145.46 A 83 37 22 0 0 147.92 148.06"/>' +
          '<g class="mercury-orbit-glint char-micro" fill="none" stroke="#F58216" stroke-width="1.7" stroke-linecap="round">' +
          '<path d="M 35.00 56.00 L 35.00 48.00"/>' +
          '<path d="M 31.54 54.00 L 38.46 50.00"/>' +
          '<path d="M 31.54 50.00 L 38.46 54.00"/>' +
          '</g>' +
          '</g>',
        orbits: [
          {
            id: 'spark',
            radius: 78,
            inclinationDeg: 66,
            tiltDeg: 22,
            eccentricity: 0.21,
            speed: 1.55,
            phaseDeg: 14,
            depthScale: 0.18,
            alignTangent: true,
            trackEye: true,
            markup:
              '<path class="mercury-orbit-spark-tail" fill="none" stroke="#FF9F2E" stroke-opacity="0.58" stroke-width="3.2" stroke-linecap="round" d="M 0 0 Q -5.0 -1.2, -10.0 -0.4"/>' +
              '<path class="mercury-orbit-spark-tail-hi char-micro" fill="none" stroke="#FFE066" stroke-opacity="0.82" stroke-width="1.4" stroke-linecap="round" d="M 0 0 Q -4.2 -0.9, -7.8 -0.3"/>' +
              '<circle class="mercury-orbit-spark-halo" cx="0" cy="0" r="5.2" fill="#FF9F2E" fill-opacity="0.36" stroke="none"/>' +
              '<circle class="mercury-orbit-spark-core" cx="0" cy="0" r="2.4" fill="#FFF6C7" stroke="#F58216" stroke-width="1.4"/>',
          },
        ],
        badgeMarkup: '',
      },
    },
  };
});

(function (root, factory) {
  'use strict';
  const pack = factory();
  if (typeof module === 'object' && module.exports) {
    module.exports = pack;
  }
  if (root) {
    root.SolarPlanetPacks = root.SolarPlanetPacks || {};
    root.SolarPlanetPacks[pack.planet] = pack;
  }
})(typeof globalThis !== 'undefined' ? globalThis : this, function () {
  'use strict';
  return {
    planet: 'venus',
    primary: 'venus/sauna-diva',
    alt: 'venus/retrograde',
    expressions: {
      'venus/sauna-diva': {
        id: 'venus/sauna-diva',
        planet: 'venus',
        label: 'Sauna Diva',
        labelVi: 'Xông Hơi Chanh Sả',
        astronomyNote: 'Nhiệt độ nhà kính 465°C nóng nhất hệ cùng mây axit sunfuric nhưng Sao Kim vẫn bình thản tận hưởng',
        backMarkup:
          '<path class="venus-sauna-aura" fill="#FFD670" fill-opacity="0.26" stroke="none" d="M 78.0 48.5 C 91.0 44.5, 109.0 44.5, 122.0 48.5 C 126.5 44.2, 131.0 41.8, 135.0 43.2 C 145.0 52.0, 160.8 72.0, 160.8 102.0 C 160.8 131.5, 133.5 156.5, 100.0 156.5 C 66.5 156.5, 39.2 131.5, 39.2 102.0 C 39.2 72.0, 55.0 52.0, 65.0 43.2 C 69.0 41.8, 73.5 44.2, 78.0 48.5 Z"/>',
        surfaceMarkup:
          '<path class="venus-sauna-flush" fill="#FF9F87" fill-opacity="0.16" stroke="none" d="M 38 78 C 52 90, 74 96, 100 96 C 126 96, 148 90, 162 78 L 162 158 L 38 158 Z"/>',
        coreMarkup:
          '<ellipse class="face-blush face-micro" cx="-26.5" cy="4.8" rx="4.6" ry="2.6" fill="#F28B7D" fill-opacity="0.60" stroke="none"/>' +
          '<ellipse class="face-blush face-micro" cx="26.5" cy="4.8" rx="4.6" ry="2.6" fill="#F28B7D" fill-opacity="0.60" stroke="none"/>' +
          '<g class="face-sweat-group">' +
          '<path class="face-sweat face-micro" fill="#B5E8FF" stroke="#231F1D" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" d="M -27.5 -16.8 C -28.9 -14.2, -30.1 -12.4, -30.1 -10.9 C -30.1 -9.4, -29.0 -8.3, -27.5 -8.3 C -26.0 -8.3, -24.9 -9.4, -24.9 -10.9 C -24.9 -12.4, -26.1 -14.2, -27.5 -16.8 Z"/>' +
          '<circle class="face-highlight face-micro" cx="-28.3" cy="-11.0" r="0.7" fill="#FFFDF8" stroke="none"/>' +
          '</g>' +
          '<g class="eye-group eye-left" data-eye-cx="-18" data-eye-cy="-1.0" data-blinkable="false" data-gaze-range="0">' +
          '<path class="face-stroke" fill="none" stroke="#231F1D" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round" d="M -24.2 -3.2 C -21.8 2.6, -14.2 2.6, -11.8 -3.2"/>' +
          '<path class="face-detail-stroke" fill="none" stroke="#231F1D" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round" d="M -23.8 -2.6 Q -26.4 -3.4, -28.0 -5.6"/>' +
          '<path class="face-detail-stroke" fill="none" stroke="#231F1D" stroke-width="2.0" stroke-linecap="round" stroke-linejoin="round" d="M -22.5 -0.4 Q -25.2 -0.6, -27.0 -1.8"/>' +
          '<path class="face-detail-stroke face-micro" fill="none" stroke="#231F1D" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" d="M -20.5 0.9 Q -22.8 1.8, -24.6 1.5"/>' +
          '</g>' +
          '<g class="eye-group eye-right" data-eye-cx="18" data-eye-cy="-1.0" data-blinkable="false" data-gaze-range="0">' +
          '<path class="face-stroke" fill="none" stroke="#231F1D" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round" d="M 11.8 -3.2 C 14.2 2.6, 21.8 2.6, 24.2 -3.2"/>' +
          '<path class="face-detail-stroke" fill="none" stroke="#231F1D" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round" d="M 23.8 -2.6 Q 26.4 -3.4, 28.0 -5.6"/>' +
          '<path class="face-detail-stroke" fill="none" stroke="#231F1D" stroke-width="2.0" stroke-linecap="round" stroke-linejoin="round" d="M 22.5 -0.4 Q 25.2 -0.6, 27.0 -1.8"/>' +
          '<path class="face-detail-stroke face-micro" fill="none" stroke="#231F1D" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" d="M 20.5 0.9 Q 22.8 1.8, 24.6 1.5"/>' +
          '</g>' +
          '<g class="mouth-group" data-mouth-cy="5.2">' +
          '<path class="face-tongue" fill="#F27B72" stroke="none" d="M -3.2 4.9 L 0 3.3 L 3.2 4.9 C 3.6 11.4, -3.6 11.4, -3.2 4.9 Z"/>' +
          '<path class="face-detail-stroke" fill="none" stroke="#231F1D" stroke-width="2.0" stroke-linecap="round" stroke-linejoin="round" d="M -3.2 4.9 C -3.6 11.4, 3.6 11.4, 3.2 4.9"/>' +
          '<path class="face-stroke" fill="none" stroke="#231F1D" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round" d="M -7.4 2.6 C -6.6 7.0, -1.3 7.0, 0 3.3 C 1.3 7.0, 6.6 7.0, 7.4 2.6"/>' +
          '</g>',
        overlayMarkup:
          '<g class="venus-towel-group">' +
          '<path class="venus-towel-shadow" fill="#C99B42" fill-opacity="0.34" stroke="none" d="M 81.0 54.0 C 92.0 51.6, 108.0 51.6, 119.0 54.0 C 110.0 56.6, 90.0 56.6, 81.0 54.0 Z"/>' +
          '<path class="venus-towel-body" fill="#FFFDF6" stroke="none" d="M 83.2 40.2 C 91.2 38.6, 108.8 38.6, 116.8 40.2 C 120.8 41.0, 121.2 44.2, 121.2 47.8 C 121.2 51.4, 119.8 55.0, 115.8 54.4 C 107.8 53.2, 92.2 53.2, 84.2 54.4 C 80.2 55.0, 78.8 51.4, 78.8 47.8 C 78.8 44.2, 79.2 41.0, 83.2 40.2 Z"/>' +
          '<path class="venus-towel-under" fill="#EFE4CE" stroke="none" d="M 78.8 47.8 C 90.0 46.2, 110.0 46.2, 121.2 47.8 C 121.2 51.4, 119.8 55.0, 115.8 54.4 C 107.8 53.2, 92.2 53.2, 84.2 54.4 C 80.2 55.0, 78.8 51.4, 78.8 47.8 Z"/>' +
          '<path class="venus-towel-trim" fill="#F28B7D" fill-opacity="0.82" stroke="none" d="M 79.6 47.6 C 90.5 45.8, 109.5 45.8, 119.6 47.6 L 119.2 50.6 C 109.2 48.9, 90.8 48.9, 80.0 50.6 Z"/>' +
          '<path class="venus-towel-end-shade" fill="#E5D5B8" fill-opacity="0.55" stroke="none" d="M 115.2 42.4 C 118.4 43.2, 119.6 45.6, 119.4 48.2 C 119.2 50.8, 117.6 52.6, 114.6 53.0 C 116.8 51.4, 117.4 49.4, 117.4 47.6 C 117.4 45.6, 116.8 43.8, 115.2 42.4 Z"/>' +
          '<path class="venus-towel-outline" fill="none" stroke="#231F1D" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round" d="M 83.2 40.2 C 91.2 38.6, 108.8 38.6, 116.8 40.2 C 120.8 41.0, 121.2 44.2, 121.2 47.8 C 121.2 51.4, 119.8 55.0, 115.8 54.4 C 107.8 53.2, 92.2 53.2, 84.2 54.4 C 80.2 55.0, 78.8 51.4, 78.8 47.8 C 78.8 44.2, 79.2 41.0, 83.2 40.2 Z"/>' +
          '<path class="venus-towel-fold char-micro" fill="none" stroke="#231F1D" stroke-width="1.8" stroke-linecap="round" d="M 82.6 47.0 C 92.0 45.5, 108.0 45.5, 115.4 46.8"/>' +
          '<path class="venus-towel-fold char-micro" fill="none" stroke="#231F1D" stroke-width="1.8" stroke-linecap="round" d="M 115.8 42.6 C 118.2 44.0, 118.8 46.2, 118.4 48.6 C 118.0 50.6, 116.8 52.0, 114.8 52.6"/>' +
          '</g>' +
          '<g class="venus-steam-group">' +
          '<path class="venus-towel-steam char-micro" fill="none" stroke="#E8A23A" stroke-width="1.9" stroke-linecap="round" d="M 92.0 34.8 C 89.6 31.4, 94.6 28.0, 92.2 23.6"/>' +
          '<path class="venus-towel-steam char-micro" fill="none" stroke="#E8A23A" stroke-width="1.9" stroke-linecap="round" d="M 108.0 34.8 C 110.4 31.4, 105.4 28.0, 107.8 23.6"/>' +
          '</g>',
        badgeMarkup: '',
      },
      'venus/retrograde': {
        id: 'venus/retrograde',
        planet: 'venus',
        label: 'Retrograde Spin',
        labelVi: 'Quay Ngược Chiều',
        astronomyNote: 'Sao Kim tự quay ngược chiều so với hầu hết hành tinh khác (cùng chiều kim đồng hồ nhìn từ cực Bắc) — Mặt Trời mọc đằng Tây',
        backMarkup:
          '<path class="venus-retro-back" fill="none" stroke="#E89A2C" stroke-opacity="0.62" stroke-width="2.0" stroke-linecap="round" d="M 70.0 29.2 C 85.0 21.0, 113.0 21.0, 129.0 28.8"/>',
        surfaceMarkup: '',
        coreMarkup:
          '<ellipse class="face-blush face-micro" cx="-26.2" cy="5.2" rx="4.0" ry="2.2" fill="#F28B7D" fill-opacity="0.38" stroke="none"/>' +
          '<ellipse class="face-blush face-micro" cx="26.2" cy="5.2" rx="4.0" ry="2.2" fill="#F28B7D" fill-opacity="0.38" stroke="none"/>' +
          '<path class="face-detail-stroke" fill="none" stroke="#231F1D" stroke-width="2.3" stroke-linecap="round" stroke-linejoin="round" d="M -24.6 -10.0 Q -18.5 -13.6, -12.4 -9.6"/>' +
          '<path class="face-detail-stroke" fill="none" stroke="#231F1D" stroke-width="2.0" stroke-linecap="round" stroke-linejoin="round" d="M 12.2 -8.2 Q 17.8 -9.4, 23.6 -7.8"/>' +
          '<g class="eye-group eye-left" data-eye-cx="-18.4" data-eye-cy="-1.6" data-blinkable="true" data-gaze-range="1.6">' +
          '<path class="face-sclera" fill="#FFFDF8" stroke="none" d="M -25.2 -4.8 L -11.6 -5.2 C -12.0 2.8, -24.8 2.8, -25.2 -4.8 Z"/>' +
          '<circle class="face-ink" cx="-21.0" cy="-1.6" r="3.4" fill="#231F1D"/>' +
          '<circle class="face-highlight" cx="-22.1" cy="-2.8" r="1.25" fill="#FFFDF8"/>' +
          '<path class="face-detail-stroke" fill="none" stroke="#231F1D" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round" d="M -25.0 -4.8 C -24.6 2.8, -12.2 2.8, -11.8 -5.2"/>' +
          '<path class="face-stroke" fill="none" stroke="#231F1D" stroke-width="2.8" stroke-linecap="round" stroke-linejoin="round" d="M -26.2 -4.8 L -11.2 -5.3"/>' +
          '</g>' +
          '<g class="eye-group eye-right" data-eye-cx="18.1" data-eye-cy="-1.6" data-blinkable="true" data-gaze-range="1.6">' +
          '<path class="face-sclera" fill="#FFFDF8" stroke="none" d="M 11.4 -5.2 L 24.8 -4.8 C 24.4 2.8, 11.8 2.8, 11.4 -5.2 Z"/>' +
          '<circle class="face-ink" cx="14.8" cy="-1.6" r="3.4" fill="#231F1D"/>' +
          '<circle class="face-highlight" cx="13.7" cy="-2.8" r="1.25" fill="#FFFDF8"/>' +
          '<path class="face-detail-stroke" fill="none" stroke="#231F1D" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round" d="M 11.6 -5.2 C 12.0 2.8, 24.2 2.8, 24.6 -4.8"/>' +
          '<path class="face-stroke" fill="none" stroke="#231F1D" stroke-width="2.8" stroke-linecap="round" stroke-linejoin="round" d="M 10.8 -5.3 L 25.8 -4.8"/>' +
          '</g>' +
          '<g class="mouth-group" data-mouth-cy="5.8">' +
          '<path class="face-stroke" fill="none" stroke="#231F1D" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round" d="M -7.4 6.6 C -1.6 8.4, 4.4 7.4, 9.0 3.3"/>' +
          '<path class="face-detail-stroke face-micro" fill="none" stroke="#231F1D" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" d="M 8.0 2.1 Q 9.6 2.9, 10.0 4.5"/>' +
          '</g>',
        overlayMarkup:
          '<g class="venus-retro-swirl">' +
          '<path class="venus-retro-glow" fill="none" stroke="#E86A17" stroke-opacity="0.34" stroke-width="5.0" stroke-linecap="round" d="M 133.0 33.2 C 118.5 23.6, 83.5 24.0, 66.0 35.0"/>' +
          '<path class="venus-retro-glow" fill="none" stroke="#E86A17" stroke-opacity="0.34" stroke-width="4.8" stroke-linecap="round" stroke-linejoin="round" d="M 69.40 27.32 L 66.00 35.00 L 74.40 35.27"/>' +
          '<path class="venus-retro-arc" fill="none" stroke="#F5A028" stroke-width="2.6" stroke-linecap="round" d="M 133.0 33.2 C 118.5 23.6, 83.5 24.0, 66.0 35.0"/>' +
          '<path class="venus-retro-head" fill="none" stroke="#F5A028" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round" d="M 69.40 27.32 L 66.00 35.00 L 74.40 35.27"/>' +
          '<path class="venus-retro-core" fill="none" stroke="#FFF2B8" stroke-width="1.2" stroke-linecap="round" d="M 133.0 33.2 C 118.5 23.6, 83.5 24.0, 66.0 35.0"/>' +
          '<path class="venus-retro-core" fill="none" stroke="#FFF2B8" stroke-width="1.1" stroke-linecap="round" stroke-linejoin="round" d="M 69.40 27.32 L 66.00 35.00 L 74.40 35.27"/>' +
          '<path class="venus-retro-wisp char-micro" fill="none" stroke="#FFD166" stroke-opacity="0.82" stroke-width="1.6" stroke-linecap="round" d="M 122.0 37.0 C 109.0 32.0, 91.0 32.2, 78.5 37.8"/>' +
          '<g class="venus-retro-glint" fill="none" stroke="#F59B23" stroke-width="1.7" stroke-linecap="round">' +
          '<path d="M 134.00 27.80 L 134.00 20.20"/>' +
          '<path d="M 130.71 25.90 L 137.29 22.10"/>' +
          '<path d="M 130.71 22.10 L 137.29 25.90"/>' +
          '</g>' +
          '<circle class="venus-retro-dot char-micro" cx="60.0" cy="29.0" r="1.4" fill="#FFD866" stroke="none"/>' +
          '<circle class="venus-retro-dot char-micro" cx="124.0" cy="20.0" r="1.4" fill="#FFD866" stroke="none"/>' +
          '</g>',
        badgeMarkup: '',
      },
    },
  };
});

(function (root, factory) {
  'use strict';
  const pack = factory();
  if (typeof module === 'object' && module.exports) {
    module.exports = pack;
  }
  if (root) {
    root.SolarPlanetPacks = root.SolarPlanetPacks || {};
    root.SolarPlanetPacks[pack.planet] = pack;
  }
})(typeof globalThis !== 'undefined' ? globalThis : this, function () {
  'use strict';
  return {
    planet: 'earth',
    primary: 'earth/shield-aurora',
    alt: 'earth/satellite-swarm',
    expressions: {
      'earth/shield-aurora': {
        id: 'earth/shield-aurora',
        planet: 'earth',
        label: 'Magnetosphere & Aurora',
        labelVi: 'Khiên Từ Trường & Cực Quang',
        astronomyNote: 'Từ trường & tầng ozon Trái Đất chặn gió Mặt Trời/UV và tạo dải cực quang xanh-tím ở hai cực',
        backMarkup:
          '<path class="earth-shield-halo" fill="#67E8F9" fill-opacity="0.24" stroke="#22D3EE" stroke-width="2.2" stroke-opacity="0.90" stroke-linecap="round" stroke-linejoin="round" d="M 100.0 39.0 C 110.0 34.0, 122.8 33.7, 134.0 38.5 C 151.5 46.0, 169.5 69.0, 169.5 99.0 C 169.5 129.0, 151.5 152.0, 134.0 159.5 C 122.8 164.3, 110.0 164.0, 100.0 159.0 C 90.0 164.0, 77.2 164.3, 66.0 159.5 C 48.5 152.0, 30.5 129.0, 30.5 99.0 C 30.5 69.0, 48.5 46.0, 66.0 38.5 C 77.2 33.7, 90.0 34.0, 100.0 39.0 Z"/>' +
          '<path class="earth-dipole-line" fill="none" stroke="#22D3EE" stroke-width="1.8" stroke-opacity="0.78" stroke-linecap="round" d="M 92.0 48.5 C 67.5 39.5, 39.5 63.0, 39.5 99.0 C 39.5 135.0, 67.5 158.5, 92.0 149.5"/>' +
          '<path class="earth-dipole-line" fill="none" stroke="#22D3EE" stroke-width="1.8" stroke-opacity="0.78" stroke-linecap="round" d="M 108.0 48.5 C 132.5 39.5, 160.5 63.0, 160.5 99.0 C 160.5 135.0, 132.5 158.5, 108.0 149.5"/>' +
          '<path class="char-outer-stroke" fill="none" stroke="#231F1D" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" d="M 29.5 77.0 C 25.2 90.5, 25.2 107.5, 29.5 121.0"/>' +
          '<path class="char-outer-stroke" fill="none" stroke="#231F1D" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" d="M 170.5 77.0 C 174.8 90.5, 174.8 107.5, 170.5 121.0"/>' +
          '<path class="char-outer-stroke char-micro" fill="none" stroke="#231F1D" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" d="M 24.0 87.5 C 21.8 94.8, 21.8 103.2, 24.0 110.5"/>' +
          '<path class="char-outer-stroke char-micro" fill="none" stroke="#231F1D" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" d="M 176.0 87.5 C 178.2 94.8, 178.2 103.2, 176.0 110.5"/>',
        surfaceMarkup:
          '<g class="earth-aurora-arc">' +
          '<path class="earth-aurora-violet" fill="#A78BFA" fill-opacity="0.68" stroke="none" d="M 48.0 60.5 C 58.0 54.0, 72.0 52.0, 88.0 54.5 C 103.0 57.0, 118.0 53.0, 134.0 51.5 C 144.0 50.5, 151.0 53.0, 155.0 57.0 L 154.0 64.5 C 144.0 60.5, 132.0 59.5, 119.0 62.5 C 106.0 65.5, 92.0 64.5, 78.0 61.5 C 66.0 59.0, 56.0 61.0, 48.0 65.5 Z"/>' +
          '<path class="earth-aurora-emerald" fill="#34D399" fill-opacity="0.88" stroke="none" d="M 46.0 63.5 C 57.0 57.0, 71.0 56.5, 84.0 60.5 C 96.0 64.2, 108.0 63.5, 120.0 59.0 C 132.0 54.5, 144.0 55.0, 155.0 60.5 L 155.0 69.5 C 144.0 64.5, 132.0 64.5, 120.0 68.5 C 108.0 72.5, 95.0 73.0, 82.0 69.0 C 69.0 65.0, 57.0 65.5, 46.0 70.5 Z"/>' +
          '<path class="earth-aurora-glow char-micro" fill="none" stroke="#A7F3D0" stroke-opacity="0.84" stroke-width="2.0" stroke-linecap="round" d="M 52.0 66.0 C 62.0 61.5, 73.0 62.0, 84.0 65.2 C 95.0 68.4, 107.0 68.0, 119.0 64.0 C 130.0 60.2, 141.0 60.5, 151.0 64.8"/>' +
          '<path class="earth-aurora-ray char-micro" fill="none" stroke="#DDD6FE" stroke-opacity="0.72" stroke-width="1.5" stroke-linecap="round" d="M 65.5 64.5 Q 63.0 59.0, 64.2 53.5"/>' +
          '<path class="earth-aurora-ray char-micro" fill="none" stroke="#A7F3D0" stroke-opacity="0.72" stroke-width="1.5" stroke-linecap="round" d="M 81.2 66.8 Q 79.4 60.5, 81.0 54.5"/>' +
          '<path class="earth-aurora-ray char-micro" fill="none" stroke="#DDD6FE" stroke-opacity="0.72" stroke-width="1.5" stroke-linecap="round" d="M 99.2 68.2 Q 100.8 62.0, 99.4 55.8"/>' +
          '<path class="earth-aurora-ray char-micro" fill="none" stroke="#A7F3D0" stroke-opacity="0.72" stroke-width="1.5" stroke-linecap="round" d="M 118.0 65.2 Q 120.2 59.2, 118.6 53.2"/>' +
          '<path class="earth-aurora-ray char-micro" fill="none" stroke="#DDD6FE" stroke-opacity="0.72" stroke-width="1.5" stroke-linecap="round" d="M 135.8 63.2 Q 138.2 57.6, 136.8 52.0"/>' +
          '</g>',
        coreMarkup:
          '<ellipse class="face-blush face-micro" cx="-25.5" cy="7.2" rx="4.2" ry="2.3" fill="#F28B7D" fill-opacity="0.45" stroke="none"/>' +
          '<ellipse class="face-blush face-micro" cx="25.5" cy="7.2" rx="4.2" ry="2.3" fill="#F28B7D" fill-opacity="0.45" stroke="none"/>' +
          '<g class="eye-group eye-left" data-eye-cx="-16.5" data-eye-cy="-3.2" data-blinkable="false" data-gaze-range="0">' +
          '<path class="face-shades-lens" fill="#1E2532" stroke="none" d="M -16.5 -10.4 C -9.2 -10.4, -6.1 -7.8, -6.4 -3.7 C -6.7 0.4, -10.2 4.0, -16.2 4.0 C -22.5 4.0, -26.6 -0.2, -27.0 -4.2 C -27.4 -8.2, -24.2 -10.4, -16.5 -10.4 Z"/>' +
          '<path class="face-shades-sheen face-micro" fill="#38BDF8" fill-opacity="0.22" stroke="none" d="M -16.5 -9.2 C -11.2 -9.2, -8.4 -7.6, -8.2 -5.0 C -13.5 -4.0, -19.8 -4.0, -25.2 -5.0 C -24.8 -7.8, -22.2 -9.2, -16.5 -9.2 Z"/>' +
          '<path class="face-shades-glint" fill="none" stroke="#FFFDF8" stroke-opacity="0.90" stroke-width="2.1" stroke-linecap="round" d="M -20.5 -7.6 L -23.6 -1.0"/>' +
          '<path class="face-shades-glint face-micro" fill="none" stroke="#FFFDF8" stroke-opacity="0.72" stroke-width="1.4" stroke-linecap="round" d="M -16.8 -7.6 L -19.2 -2.4"/>' +
          '<path class="face-shades-frame" fill="none" stroke="#231F1D" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round" d="M -16.5 -10.4 C -9.2 -10.4, -6.1 -7.8, -6.4 -3.7 C -6.7 0.4, -10.2 4.0, -16.2 4.0 C -22.5 4.0, -26.6 -0.2, -27.0 -4.2 C -27.4 -8.2, -24.2 -10.4, -16.5 -10.4 Z"/>' +
          '</g>' +
          '<g class="eye-group eye-right" data-eye-cx="16.5" data-eye-cy="-3.2" data-blinkable="false" data-gaze-range="0">' +
          '<path class="face-shades-lens" fill="#1E2532" stroke="none" d="M 16.5 -10.4 C 24.2 -10.4, 27.4 -8.2, 27.0 -4.2 C 26.6 -0.2, 22.5 4.0, 16.2 4.0 C 10.2 4.0, 6.7 0.4, 6.4 -3.7 C 6.1 -7.8, 9.2 -10.4, 16.5 -10.4 Z"/>' +
          '<path class="face-shades-sheen face-micro" fill="#38BDF8" fill-opacity="0.22" stroke="none" d="M 16.5 -9.2 C 22.2 -9.2, 24.8 -7.8, 25.2 -5.0 C 19.8 -4.0, 13.5 -4.0, 8.2 -5.0 C 8.4 -7.6, 11.2 -9.2, 16.5 -9.2 Z"/>' +
          '<path class="face-shades-glint" fill="none" stroke="#FFFDF8" stroke-opacity="0.90" stroke-width="2.1" stroke-linecap="round" d="M 12.5 -7.6 L 9.4 -1.0"/>' +
          '<path class="face-shades-glint face-micro" fill="none" stroke="#FFFDF8" stroke-opacity="0.72" stroke-width="1.4" stroke-linecap="round" d="M 16.2 -7.6 L 13.8 -2.4"/>' +
          '<path class="face-shades-frame" fill="none" stroke="#231F1D" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round" d="M 16.5 -10.4 C 24.2 -10.4, 27.4 -8.2, 27.0 -4.2 C 26.6 -0.2, 22.5 4.0, 16.2 4.0 C 10.2 4.0, 6.7 0.4, 6.4 -3.7 C 6.1 -7.8, 9.2 -10.4, 16.5 -10.4 Z"/>' +
          '</g>' +
          '<path class="face-shades-bridge" fill="none" stroke="#231F1D" stroke-width="2.7" stroke-linecap="round" d="M -6.6 -7.4 Q 0 -9.6, 6.6 -7.4"/>' +
          '<path class="face-shades-arm" fill="none" stroke="#231F1D" stroke-width="2.4" stroke-linecap="round" d="M -26.8 -7.4 L -30.2 -8.4"/>' +
          '<path class="face-shades-arm" fill="none" stroke="#231F1D" stroke-width="2.4" stroke-linecap="round" d="M 26.8 -7.4 L 30.2 -8.4"/>' +
          '<g class="mouth-group" data-mouth-cy="10.4">' +
          '<path class="face-stroke" fill="none" stroke="#231F1D" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round" d="M -7.6 9.2 C -6.2 13.2, -1.4 13.2, 0 9.5 C 1.4 13.4, 7.2 13.2, 9.8 8.0"/>' +
          '<path class="face-detail-stroke face-micro" fill="none" stroke="#231F1D" stroke-width="1.8" stroke-linecap="round" d="M 9.8 6.4 C 11.4 7.0, 12.0 8.4, 11.4 9.8"/>' +
          '</g>',
        overlayMarkup: '',
        badgeMarkup: '',
      },
      'earth/satellite-swarm': {
        id: 'earth/satellite-swarm',
        planet: 'earth',
        label: 'Satellite Swarm',
        labelVi: 'Bầy Vệ Tinh Vo Ve',
        astronomyNote: 'Trái Đất là hành tinh duy nhất có hàng nghìn vệ tinh nhân tạo và trạm không gian quay vo ve quanh quỹ đạo gần (LEO)',
        backMarkup: '',
        surfaceMarkup: '',
        coreMarkup:
          '<ellipse class="face-blush face-micro" cx="-25.5" cy="5.0" rx="4.2" ry="2.4" fill="#F28B7D" fill-opacity="0.48" stroke="none"/>' +
          '<ellipse class="face-blush face-micro" cx="25.5" cy="5.0" rx="4.2" ry="2.4" fill="#F28B7D" fill-opacity="0.48" stroke="none"/>' +
          '<path class="face-detail-stroke" fill="none" stroke="#231F1D" stroke-width="2.0" stroke-linecap="round" d="M -23.5 -10.8 Q -18.0 -13.0, -12.5 -10.2"/>' +
          '<path class="face-detail-stroke" fill="none" stroke="#231F1D" stroke-width="2.0" stroke-linecap="round" d="M 12.2 -9.4 Q 18.0 -10.8, 23.6 -8.8"/>' +
          '<g class="eye-group eye-left" data-eye-cx="-15.8" data-eye-cy="-3.2" data-blinkable="true" data-gaze-range="2.8">' +
          '<ellipse class="face-ink" cx="-15.8" cy="-3.2" rx="4.2" ry="4.9" fill="#231F1D" stroke="none"/>' +
          '<circle class="face-highlight" cx="-14.2" cy="-5.0" r="1.55" fill="#FFFDF8" stroke="none"/>' +
          '</g>' +
          '<g class="eye-group eye-right" data-eye-cx="20.2" data-eye-cy="-3.2" data-blinkable="true" data-gaze-range="2.8">' +
          '<ellipse class="face-ink" cx="20.2" cy="-3.2" rx="4.2" ry="4.9" fill="#231F1D" stroke="none"/>' +
          '<circle class="face-highlight" cx="21.8" cy="-5.0" r="1.55" fill="#FFFDF8" stroke="none"/>' +
          '</g>' +
          '<g class="mouth-group" data-mouth-cy="5.4">' +
          '<ellipse class="face-mouth-o" cx="1.0" cy="5.4" rx="2.9" ry="3.4" fill="#3A1F1D" stroke="#231F1D" stroke-width="2.2"/>' +
          '</g>' +
          '<g class="face-sweat-group">' +
          '<path class="face-sweat face-micro" fill="#8AD4FA" stroke="#231F1D" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" d="M -28.0 -16.4 C -29.4 -13.8, -30.6 -12.0, -30.6 -10.4 C -30.6 -8.9, -29.5 -7.8, -28.0 -7.8 C -26.5 -7.8, -25.4 -8.9, -25.4 -10.4 C -25.4 -12.0, -26.6 -13.8, -28.0 -16.4 Z"/>' +
          '<circle class="face-highlight face-micro" cx="-28.8" cy="-10.5" r="0.7" fill="#FFFDF8" stroke="none"/>' +
          '</g>',
        overlayMarkup:
          '<g class="earth-starlink">' +
          '<circle class="earth-starlink-dot char-micro" cx="82.0" cy="33.0" r="1.7" fill="#E0F2FE" stroke="#0284C7" stroke-width="1.0"/>' +
          '<circle class="earth-starlink-dot char-micro" cx="98.0" cy="29.5" r="1.7" fill="#E0F2FE" stroke="#0284C7" stroke-width="1.0"/>' +
          '<circle class="earth-starlink-dot char-micro" cx="114.0" cy="30.5" r="1.7" fill="#E0F2FE" stroke="#0284C7" stroke-width="1.0"/>' +
          '</g>',
        orbits: [
          {
            id: 'iss',
            radius: 75,
            inclinationDeg: 68,
            tiltDeg: -34,
            eccentricity: 0,
            speed: 1.12,
            phaseDeg: 12,
            depthScale: 0.22,
            trackEye: true,
            markup:
              '<path class="earth-sat-strut char-outer-stroke" fill="none" stroke="#231F1D" stroke-width="2.2" stroke-linecap="round" d="M -6.00 3.19 L -4.06 2.16"/>' +
              '<path class="earth-sat-strut char-outer-stroke" fill="none" stroke="#231F1D" stroke-width="2.2" stroke-linecap="round" d="M 4.06 -2.16 L 6.00 -3.19"/>' +
              '<path class="earth-sat-wing" fill="#3B82F6" stroke="none" d="M -17.59 4.82 L -7.88 -0.34 L -4.13 6.72 L -13.84 11.89 Z"/>' +
              '<path class="earth-sat-wing-hi" fill="#60A5FA" stroke="none" d="M -17.05 4.99 L -8.05 0.20 L -6.50 3.12 L -15.50 7.90 Z"/>' +
              '<path class="earth-sat-grid char-micro" fill="none" stroke="#93C5FD" stroke-width="1.0" stroke-linecap="round" d="M -12.55 2.60 L -9.17 8.95"/>' +
              '<path class="earth-sat-grid char-micro" fill="none" stroke="#93C5FD" stroke-width="1.0" stroke-linecap="round" d="M -15.36 8.17 L -6.36 3.38"/>' +
              '<path class="earth-sat-wing-outline" fill="none" stroke="#231F1D" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" d="M -17.59 4.82 L -7.88 -0.34 L -4.13 6.72 L -13.84 11.89 Z"/>' +
              '<path class="earth-sat-wing" fill="#3B82F6" stroke="none" d="M 4.13 -6.72 L 13.84 -11.89 L 17.59 -4.82 L 7.88 0.34 Z"/>' +
              '<path class="earth-sat-wing-hi" fill="#60A5FA" stroke="none" d="M 4.67 -6.56 L 13.67 -11.35 L 15.22 -8.43 L 6.22 -3.65 Z"/>' +
              '<path class="earth-sat-grid char-micro" fill="none" stroke="#93C5FD" stroke-width="1.0" stroke-linecap="round" d="M 9.17 -8.95 L 12.55 -2.60"/>' +
              '<path class="earth-sat-grid char-micro" fill="none" stroke="#93C5FD" stroke-width="1.0" stroke-linecap="round" d="M 6.36 -3.38 L 15.36 -8.17"/>' +
              '<path class="earth-sat-wing-outline" fill="none" stroke="#231F1D" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" d="M 4.13 -6.72 L 13.84 -11.89 L 17.59 -4.82 L 7.88 0.34 Z"/>' +
              '<path class="earth-sat-bus" fill="#E2E8F0" stroke="none" d="M -6.32 -2.08 L 1.81 -6.40 L 6.32 2.08 L -1.81 6.40 Z"/>' +
              '<path class="earth-sat-bus-hi" fill="#F8FAFC" stroke="none" d="M -5.77 -1.91 L 1.64 -5.86 L 3.47 -2.41 L -3.94 1.53 Z"/>' +
              '<path class="earth-sat-bus-outline" fill="none" stroke="#231F1D" stroke-width="2.0" stroke-linecap="round" stroke-linejoin="round" d="M -6.32 -2.08 L 1.81 -6.40 L 6.32 2.08 L -1.81 6.40 Z"/>' +
              '<circle class="earth-sat-beacon" cx="-0.47" cy="-0.88" r="1.5" fill="#F43F5E" stroke="none"/>' +
              '<path class="earth-sat-dish char-outer-stroke" fill="none" stroke="#231F1D" stroke-width="1.8" stroke-linecap="round" d="M 1.90 4.43 L 3.21 6.90"/>' +
              '<path class="earth-sat-dish char-outer-stroke" fill="none" stroke="#231F1D" stroke-width="1.8" stroke-linecap="round" d="M 0.19 7.60 Q 3.97 8.31, 5.49 4.78"/>' +
              '<path class="earth-sat-ping char-micro" fill="none" stroke="#38BDF8" stroke-width="1.8" stroke-linecap="round" d="M 3.33 13.77 A 6 6 0 0 1 -1.55 10.72"/>' +
              '<path class="earth-sat-ping char-micro" fill="none" stroke="#38BDF8" stroke-width="1.8" stroke-linecap="round" d="M 3.09 17.96 A 10.2 10.2 0 0 1 -5.21 12.78"/>',
          },
          {
            id: 'sputnik',
            radius: 82,
            inclinationDeg: 62,
            tiltDeg: 40,
            eccentricity: 0.14,
            speed: 0.78,
            phaseDeg: 125,
            depthScale: 0.2,
            markup:
              '<path class="char-outer-stroke" fill="none" stroke="#231F1D" stroke-width="1.7" stroke-linecap="round" d="M -5.2 1.6 L -16.4 5.4"/>' +
              '<path class="char-outer-stroke" fill="none" stroke="#231F1D" stroke-width="1.7" stroke-linecap="round" d="M -4.4 3.6 L -14.2 11.2"/>' +
              '<path class="char-outer-stroke" fill="none" stroke="#231F1D" stroke-width="1.7" stroke-linecap="round" d="M -2.6 5.0 L -8.4 15.8"/>' +
              '<circle class="earth-sputnik-body" cx="0" cy="0" r="5.6" fill="#E2E8F0" stroke="#231F1D" stroke-width="2.0"/>' +
              '<circle class="earth-sputnik-glint" cx="-1.8" cy="-2.0" r="1.7" fill="#FFFFFF" stroke="none"/>',
          },
        ],
        badgeMarkup: '',
      },
    },
  };
});

(function (root, factory) {
  'use strict';
  const pack = factory();
  if (typeof module === 'object' && module.exports) {
    module.exports = pack;
  }
  if (root) {
    root.SolarPlanetPacks = root.SolarPlanetPacks || {};
    root.SolarPlanetPacks[pack.planet] = pack;
  }
})(typeof globalThis !== 'undefined' ? globalThis : this, function () {
  'use strict';
  return {
    planet: 'mars',
    primary: 'mars/dust-storm',
    alt: 'mars/hold-air',
    expressions: {
      'mars/dust-storm': {
        id: 'mars/dust-storm',
        planet: 'mars',
        label: 'Global Dust Storm',
        labelVi: 'Bão Bụi Toàn Cầu',
        astronomyNote: 'Bão bụi khổng lồ trên Sao Hỏa có thể bao trùm toàn hành tinh suốt nhiều tuần liền',
        backMarkup:
          '<g class="mars-dust-swirl">' +
          '<path class="mars-dust-vortex-back" fill="#F7A866" fill-opacity="0.82" stroke="none" d="M 48.0 125.0 C 35.0 123.0, 24.5 115.0, 24.5 104.5 C 24.5 95.5, 33.5 91.0, 42.0 95.0 C 36.5 97.5, 34.5 102.0, 36.5 107.0 C 38.5 112.0, 44.0 115.0, 50.0 115.5 Z"/>' +
          '<path class="mars-dust-vortex-back" fill="#F7A866" fill-opacity="0.78" stroke="none" d="M 146.0 129.0 C 161.0 123.0, 173.0 109.5, 175.0 93.0 C 176.8 79.5, 170.8 70.0, 161.5 67.5 C 168.0 74.0, 169.0 83.0, 165.0 92.5 C 161.0 102.0, 153.5 110.5, 145.0 116.5 Z"/>' +
          '<path class="mars-dust-vortex-hi char-micro" fill="#FAD49B" fill-opacity="0.68" stroke="none" d="M 151.0 122.0 C 162.5 115.0, 170.0 103.5, 171.0 91.0 C 168.0 102.0, 160.5 111.5, 150.0 118.0 Z"/>' +
          '</g>',
        surfaceMarkup:
          '<path class="mars-dust-haze" fill="#F7A866" fill-opacity="0.46" stroke="none" d="M 36.0 114.0 C 66.0 106.0, 116.0 86.0, 164.0 63.0 L 164.0 80.0 C 122.0 102.0, 74.0 122.0, 36.0 132.0 Z"/>' +
          '<path class="mars-dust-haze" fill="#F7A866" fill-opacity="0.46" stroke="none" d="M 36.0 135.0 C 76.0 132.0, 118.0 118.0, 164.0 96.0 L 164.0 112.0 C 122.0 128.0, 80.0 138.0, 36.0 139.0 Z"/>' +
          '<path class="mars-dust-sheen" fill="#FAD49B" fill-opacity="0.34" stroke="none" d="M 36.0 123.0 C 74.0 114.0, 120.0 96.0, 164.0 70.0 L 164.0 78.0 C 122.0 102.0, 78.0 119.0, 36.0 128.0 Z"/>' +
          '<path class="mars-dust-sheen" fill="#FAD49B" fill-opacity="0.34" stroke="none" d="M 42.0 94.0 C 72.0 86.0, 114.0 73.0, 156.0 62.0 L 156.0 68.0 C 116.0 79.0, 74.0 91.0, 42.0 99.0 Z"/>',
        coreMarkup:
          '<ellipse class="face-blush face-micro" cx="-26.2" cy="4.4" rx="4.2" ry="2.4" fill="#FF9E8A" fill-opacity="0.58"/>' +
          '<ellipse class="face-blush face-micro" cx="26.2" cy="4.4" rx="4.2" ry="2.4" fill="#FF9E8A" fill-opacity="0.58"/>' +
          '<path class="face-detail-stroke" fill="none" stroke="#231F1D" stroke-width="2.1" stroke-linecap="round" d="M -24.6 -10.2 Q -18.8 -9.2, -13.4 -6.0"/>' +
          '<path class="face-detail-stroke" fill="none" stroke="#231F1D" stroke-width="2.1" stroke-linecap="round" d="M 24.6 -10.2 Q 18.8 -9.2, 13.4 -6.0"/>' +
          '<g class="eye-group eye-left" data-eye-cx="-18.5" data-eye-cy="-1.4" data-blinkable="false" data-gaze-range="0">' +
          '<path class="face-stroke" fill="none" stroke="#231F1D" stroke-width="2.8" stroke-linecap="round" stroke-linejoin="round" d="M -23.6 -5.8 L -13.4 -1.4 L -23.6 3.0"/>' +
          '</g>' +
          '<g class="eye-group eye-right" data-eye-cx="18.5" data-eye-cy="-1.4" data-blinkable="false" data-gaze-range="0">' +
          '<path class="face-stroke" fill="none" stroke="#231F1D" stroke-width="2.8" stroke-linecap="round" stroke-linejoin="round" d="M 23.6 -5.8 L 13.4 -1.4 L 23.6 3.0"/>' +
          '</g>' +
          '<g class="mouth-group" data-mouth-cy="6.2">' +
          '<path class="face-stroke" fill="none" stroke="#231F1D" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round" d="M -8.6 6.2 C -6.6 3.6, -4.6 3.6, -2.8 6.2 S 1.0 8.8, 2.8 6.2 S 6.8 3.6, 8.6 6.2"/>' +
          '</g>',
        overlayMarkup:
          '<g class="mars-dust-ribbon">' +
          '<path class="mars-dust-ribbon-front" fill="#FAD49B" fill-opacity="0.78" stroke="none" d="M 32.0 116.5 C 54.0 132.0, 88.0 136.5, 124.0 132.0 C 147.0 129.0, 165.0 121.0, 174.5 106.0 C 179.0 98.5, 180.0 91.0, 177.5 85.0 C 178.5 92.0, 176.5 98.5, 171.5 104.5 C 161.0 118.0, 143.0 126.0, 118.0 129.0 C 84.0 133.0, 52.0 128.5, 32.0 116.5 Z"/>' +
          '<path class="mars-dust-ribbon-streak char-micro" fill="#F7A866" fill-opacity="0.62" stroke="none" d="M 48.0 126.5 C 76.0 134.5, 112.0 135.0, 140.0 129.0 C 156.0 125.5, 168.0 117.5, 174.5 105.5 C 167.5 119.5, 152.5 129.0, 132.0 133.0 C 103.0 138.0, 72.0 136.5, 48.0 126.5 Z"/>' +
          '<path class="char-outer-stroke" fill="none" stroke="#231F1D" stroke-width="2.1" stroke-linecap="round" d="M 22.5 104.5 C 21.5 96.5, 28.0 89.5, 36.5 90.0"/>' +
          '<path class="char-outer-stroke" fill="none" stroke="#231F1D" stroke-width="2.0" stroke-linecap="round" d="M 27.5 117.5 C 32.0 122.5, 38.0 126.0, 45.0 128.0"/>' +
          '<path class="char-outer-stroke" fill="none" stroke="#231F1D" stroke-width="2.1" stroke-linecap="round" d="M 164.0 70.5 C 173.5 70.5, 181.5 78.5, 181.5 89.5"/>' +
          '<path class="char-outer-stroke" fill="none" stroke="#231F1D" stroke-width="2.0" stroke-linecap="round" d="M 181.0 98.5 C 178.5 111.5, 169.5 122.5, 156.5 129.0"/>' +
          '<circle class="mars-dust-mote char-micro" cx="27.5" cy="88.5" r="1.6" fill="#F7A866" stroke="#231F1D" stroke-width="1.3"/>' +
          '<circle class="mars-dust-mote char-micro" cx="183.0" cy="79.5" r="1.7" fill="#FAD49B" stroke="#231F1D" stroke-width="1.3"/>' +
          '<circle class="mars-dust-mote char-micro" cx="174.5" cy="127.0" r="1.5" fill="#F7A866" stroke="#231F1D" stroke-width="1.3"/>' +
          '</g>',
        orbits: [
          {
            id: 'dust-inner',
            radius: 69,
            inclinationDeg: 74,
            tiltDeg: -22,
            eccentricity: 0.08,
            speed: 1.75,
            phaseDeg: 16,
            depthScale: 0.22,
            markup:
              '<circle class="mars-dust-pebble" cx="0" cy="0" r="2.8" fill="#D97A4A" stroke="#231F1D" stroke-width="1.6"/>' +
              '<circle class="mars-dust-pebble-hi char-micro" cx="-0.96" cy="-0.94" r="0.8" fill="#FAD49B" stroke="none"/>',
          },
          {
            id: 'dust-outer',
            radius: 83,
            inclinationDeg: 66,
            tiltDeg: 14,
            eccentricity: 0.12,
            speed: 1.05,
            phaseDeg: 195,
            depthScale: 0.18,
            markup:
              '<circle class="mars-dust-pebble" cx="0" cy="0" r="2.2" fill="#F0A56B" stroke="#231F1D" stroke-width="1.5"/>',
          },
        ],
        badgeMarkup: '',
      },
      'mars/hold-air': {
        id: 'mars/hold-air',
        planet: 'mars',
        label: 'Hold My Atmosphere',
        labelVi: 'Giữ Khí Quyển Mong Manh',
        astronomyNote: 'Do mất từ trường từ hàng tỷ năm trước, khí quyển mỏng của Sao Hỏa liên tục bị gió Mặt Trời thổi bay',
        backMarkup:
          '<g class="mars-aura-shatter">' +
          '<g class="mars-aura-shard mars-shard-n">' +
          '<path class="mars-atmo-shell" fill="#93E5FF" fill-opacity="0.44" stroke="none" d="M 74.8 42.63 A 64.5 64.5 0 0 1 124.16 42.2 L 119.05 46.69 A 58.5 58.5 0 0 0 79.99 47.03 Z"/>' +
          '<path class="mars-atmo-rim" fill="none" stroke="#38BDF8" stroke-opacity="0.90" stroke-width="2.0" stroke-linecap="round" d="M 74.8 42.63 A 64.5 64.5 0 0 1 124.16 42.2"/>' +
          '</g>' +
          '<g class="mars-aura-shard mars-shard-ne">' +
          '<path class="mars-atmo-shell" fill="#93E5FF" fill-opacity="0.44" stroke="none" d="M 139.12 50.09 A 65 65 0 0 1 163.81 89.6 L 156.51 86.86 A 58.5 58.5 0 0 0 137.6 57.19 Z"/>' +
          '<path class="mars-atmo-rim" fill="none" stroke="#38BDF8" stroke-opacity="0.90" stroke-width="2.0" stroke-linecap="round" d="M 139.12 50.09 A 65 65 0 0 1 163.81 89.6"/>' +
          '</g>' +
          '<g class="mars-aura-shard mars-shard-se">' +
          '<path class="mars-atmo-shell" fill="#93E5FF" fill-opacity="0.44" stroke="none" d="M 164.15 108.74 A 64.5 64.5 0 0 1 142.32 150.68 L 140.64 144.08 A 58.5 58.5 0 0 0 157.61 112.16 Z"/>' +
          '<path class="mars-atmo-rim" fill="none" stroke="#38BDF8" stroke-opacity="0.90" stroke-width="2.0" stroke-linecap="round" d="M 164.15 108.74 A 64.5 64.5 0 0 1 142.32 150.68"/>' +
          '</g>' +
          '<g class="mars-aura-shard mars-shard-s">' +
          '<path class="mars-atmo-shell" fill="#93E5FF" fill-opacity="0.44" stroke="none" d="M 126.23 160.92 A 64.5 64.5 0 0 1 73.77 160.92 L 79.04 156.61 A 58.5 58.5 0 0 0 120.96 156.61 Z"/>' +
          '<path class="mars-atmo-rim" fill="none" stroke="#38BDF8" stroke-opacity="0.90" stroke-width="2.0" stroke-linecap="round" d="M 126.23 160.92 A 64.5 64.5 0 0 1 73.77 160.92"/>' +
          '</g>' +
          '<g class="mars-aura-shard mars-shard-sw">' +
          '<path class="mars-atmo-shell" fill="#93E5FF" fill-opacity="0.44" stroke="none" d="M 57.68 150.68 A 64.5 64.5 0 0 1 35.98 109.86 L 42.57 113.16 A 58.5 58.5 0 0 0 59.36 144.08 Z"/>' +
          '<path class="mars-atmo-rim" fill="none" stroke="#38BDF8" stroke-opacity="0.90" stroke-width="2.0" stroke-linecap="round" d="M 57.68 150.68 A 64.5 64.5 0 0 1 35.98 109.86"/>' +
          '</g>' +
          '<g class="mars-aura-shard mars-shard-nw">' +
          '<path class="mars-atmo-shell" fill="#93E5FF" fill-opacity="0.44" stroke="none" d="M 35.8 91.83 A 65 65 0 0 1 59.09 51.49 L 60.52 58.15 A 59 59 0 0 0 42.51 88.73 Z"/>' +
          '<path class="mars-atmo-rim" fill="none" stroke="#38BDF8" stroke-opacity="0.90" stroke-width="2.0" stroke-linecap="round" d="M 35.8 91.83 A 65 65 0 0 1 59.09 51.49"/>' +
          '</g>' +
          '</g>',
        surfaceMarkup:
          '<path class="mars-thin-air-glaze" fill="#BAE6FD" fill-opacity="0.24" stroke="none" d="M 129.0 51.0 C 145.0 68.0, 152.0 96.0, 145.5 124.5 L 158.0 124.5 L 158.0 50.0 Z"/>' +
          '<path class="mars-thin-air-glaze" fill="#BAE6FD" fill-opacity="0.20" stroke="none" d="M 71.0 51.0 C 55.0 68.0, 48.0 96.0, 54.5 124.5 L 42.0 124.5 L 42.0 50.0 Z"/>',
        coreMarkup:
          '<path class="face-detail-stroke" fill="none" stroke="#231F1D" stroke-width="2.2" stroke-linecap="round" d="M -24.8 -9.8 Q -19.0 -11.4, -13.2 -12.6"/>' +
          '<path class="face-detail-stroke" fill="none" stroke="#231F1D" stroke-width="2.2" stroke-linecap="round" d="M 13.2 -12.6 Q 19.0 -11.4, 24.8 -9.8"/>' +
          '<g class="eye-group eye-left" data-eye-cx="-18.2" data-eye-cy="-1.6" data-blinkable="true" data-gaze-range="2.4">' +
          '<circle class="face-sclera" cx="-18.2" cy="-1.6" r="6.8" fill="#FFFDF8" stroke="none"/>' +
          '<path class="face-tear-pool" fill="#7DD3FC" stroke="none" d="M -24.2 1.2 C -21.6 5.2, -14.8 5.2, -12.2 1.2 C -15.0 3.0, -21.4 3.0, -24.2 1.2 Z"/>' +
          '<circle class="face-ink" cx="-16.2" cy="-2.7" r="2.1" fill="#231F1D"/>' +
          '<circle class="face-highlight face-micro" cx="-16.9" cy="-3.4" r="0.8" fill="#FFFDF8"/>' +
          '<circle class="face-highlight" cx="-21.4" cy="2.6" r="1.2" fill="#FFFDF8"/>' +
          '<circle class="face-highlight face-micro" cx="-19.0" cy="3.5" r="0.7" fill="#FFFDF8"/>' +
          '<circle class="face-stroke" cx="-18.2" cy="-1.6" r="6.8" fill="none" stroke="#231F1D" stroke-width="2.5"/>' +
          '</g>' +
          '<g class="eye-group eye-right" data-eye-cx="18.2" data-eye-cy="-1.6" data-blinkable="true" data-gaze-range="2.4">' +
          '<circle class="face-sclera" cx="18.2" cy="-1.6" r="6.8" fill="#FFFDF8" stroke="none"/>' +
          '<path class="face-tear-pool" fill="#7DD3FC" stroke="none" d="M 12.2 1.2 C 14.8 5.2, 21.6 5.2, 24.2 1.2 C 21.4 3.0, 15.0 3.0, 12.2 1.2 Z"/>' +
          '<circle class="face-ink" cx="20.2" cy="-2.7" r="2.1" fill="#231F1D"/>' +
          '<circle class="face-highlight face-micro" cx="19.5" cy="-3.4" r="0.8" fill="#FFFDF8"/>' +
          '<circle class="face-highlight" cx="15.0" cy="2.6" r="1.2" fill="#FFFDF8"/>' +
          '<circle class="face-highlight face-micro" cx="17.4" cy="3.5" r="0.7" fill="#FFFDF8"/>' +
          '<circle class="face-stroke" cx="18.2" cy="-1.6" r="6.8" fill="none" stroke="#231F1D" stroke-width="2.5"/>' +
          '</g>' +
          '<g class="mouth-group" data-mouth-cy="7.8">' +
          '<path class="face-stroke" fill="none" stroke="#231F1D" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round" d="M -9.6 7.8 C -7.4 4.6, -5.0 4.6, -3.0 7.8 S 1.4 11.0, 3.4 7.8 S 7.6 4.6, 9.6 7.8"/>' +
          '</g>',
        overlayMarkup:
          '<g class="mars-aura-burst">' +
          '<g class="mars-aura-shard mars-shard-n">' +
          '<path class="mars-aura-chip" fill="#E0F2FE" stroke="#38BDF8" stroke-width="1.45" stroke-linejoin="round" d="M 105.39 25.01 L 107.39 29.84 L 104.81 33.27 L 102.73 29.52 Z"/>' +
          '<g class="char-micro">' +
          '<path class="mars-aura-crack" fill="none" stroke="#7DD3FC" stroke-width="1.6" stroke-linecap="round" d="M 133.5 43.98 L 137 37.91"/>' +
          '<circle class="mars-air-puff" cx="84.2" cy="27.66" r="2.4" fill="#E0F2FE" stroke="#38BDF8" stroke-width="1.35"/>' +
          '<circle class="mars-air-puff" cx="122.8" cy="27.41" r="1.7" fill="#BAE6FD" stroke="#38BDF8" stroke-width="1.2"/>' +
          '</g>' +
          '</g>' +
          '<g class="mars-aura-shard mars-shard-ne">' +
          '<path class="mars-aura-chip" fill="#E0F2FE" stroke="#38BDF8" stroke-width="1.45" stroke-linejoin="round" d="M 172.73 72.62 L 169.08 76.76 L 164.63 75.89 L 167.22 72.18 Z"/>' +
          '<g class="char-micro">' +
          '<path class="mars-aura-crack" fill="none" stroke="#7DD3FC" stroke-width="1.6" stroke-linecap="round" d="M 166.96 99.66 L 174.95 99.38"/>' +
          '<circle class="mars-air-puff" cx="176.3" cy="85.78" r="2.3" fill="#E0F2FE" stroke="#38BDF8" stroke-width="1.35"/>' +
          '<circle class="mars-air-puff" cx="161.35" cy="60.62" r="1.6" fill="#BAE6FD" stroke="#38BDF8" stroke-width="1.2"/>' +
          '</g>' +
          '</g>' +
          '<g class="mars-aura-shard mars-shard-se">' +
          '<path class="mars-aura-chip" fill="#E0F2FE" stroke="#38BDF8" stroke-width="1.45" stroke-linejoin="round" d="M 169.03 138.71 L 163.80 138.58 L 161.72 134.82 L 166.00 134.44 Z"/>' +
          '<g class="char-micro">' +
          '<path class="mars-aura-crack" fill="none" stroke="#7DD3FC" stroke-width="1.6" stroke-linecap="round" d="M 135.5 158.82 L 139.21 164.76"/>' +
          '<circle class="mars-air-puff" cx="174.98" cy="123.5" r="2.4" fill="#E0F2FE" stroke="#38BDF8" stroke-width="1.35"/>' +
          '<circle class="mars-air-puff" cx="157.22" cy="153.52" r="1.7" fill="#BAE6FD" stroke="#38BDF8" stroke-width="1.2"/>' +
          '</g>' +
          '</g>' +
          '<g class="mars-aura-shard mars-shard-s">' +
          '<path class="mars-aura-chip" fill="#E0F2FE" stroke="#38BDF8" stroke-width="1.45" stroke-linejoin="round" d="M 97.28 179.90 L 94.98 174.87 L 97.58 171.16 L 99.92 175.05 Z"/>' +
          '<g class="char-micro">' +
          '<path class="mars-aura-crack" fill="none" stroke="#7DD3FC" stroke-width="1.6" stroke-linecap="round" d="M 64.5 158.82 L 60.79 164.76"/>' +
          '<circle class="mars-air-puff" cx="116.01" cy="177.32" r="2.3" fill="#E0F2FE" stroke="#38BDF8" stroke-width="1.35"/>' +
          '<circle class="mars-air-puff" cx="78.5" cy="176.98" r="1.7" fill="#BAE6FD" stroke="#38BDF8" stroke-width="1.2"/>' +
          '</g>' +
          '</g>' +
          '<g class="mars-aura-shard mars-shard-sw">' +
          '<path class="mars-aura-chip" fill="#E0F2FE" stroke="#38BDF8" stroke-width="1.45" stroke-linejoin="round" d="M 26.07 127.45 L 29.74 123.72 L 33.90 124.76 L 31.26 128.14 Z"/>' +
          '<g class="char-micro">' +
          '<path class="mars-aura-crack" fill="none" stroke="#7DD3FC" stroke-width="1.6" stroke-linecap="round" d="M 33.01 100.83 L 25.01 100.69"/>' +
          '<circle class="mars-air-puff" cx="22.96" cy="114.2" r="2.3" fill="#E0F2FE" stroke="#38BDF8" stroke-width="1.35"/>' +
          '<circle class="mars-air-puff" cx="36.4" cy="141.74" r="1.6" fill="#BAE6FD" stroke="#38BDF8" stroke-width="1.2"/>' +
          '</g>' +
          '</g>' +
          '<g class="mars-aura-shard mars-shard-nw">' +
          '<path class="mars-aura-chip" fill="#E0F2FE" stroke="#38BDF8" stroke-width="1.45" stroke-linejoin="round" d="M 25.29 77.72 L 30.32 76.97 L 32.95 80.21 L 28.92 81.29 Z"/>' +
          '<g class="char-micro">' +
          '<path class="mars-aura-crack" fill="none" stroke="#7DD3FC" stroke-width="1.6" stroke-linecap="round" d="M 65.49 44.57 L 61.89 38.57"/>' +
          '<circle class="mars-air-puff" cx="59.2" cy="36.7" r="2.2" fill="#E0F2FE" stroke="#38BDF8" stroke-width="1.35"/>' +
          '<circle class="mars-air-puff" cx="31.58" cy="62.5" r="1.6" fill="#BAE6FD" stroke="#38BDF8" stroke-width="1.2"/>' +
          '</g>' +
          '</g>' +
          '</g>',
        badgeMarkup: '',
      },
    },
  };
});

(function (root, factory) {
  'use strict';
  const pack = factory();
  if (typeof module === 'object' && module.exports) {
    module.exports = pack;
  }
  if (root) {
    root.SolarPlanetPacks = root.SolarPlanetPacks || {};
    root.SolarPlanetPacks[pack.planet] = pack;
  }
})(typeof globalThis !== 'undefined' ? globalThis : this, function () {
  'use strict';
  return {
    planet: 'jupiter',
    primary: 'jupiter/slingshot',
    alt: 'jupiter/bruised',
    expressions: {
      'jupiter/slingshot': {
        id: 'jupiter/slingshot',
        planet: 'jupiter',
        label: 'Asteroid Slingshot',
        labelVi: 'Ná Trọng Lực Ném Đá',
        astronomyNote: 'Sao Mộc nặng hơn 2 lần toàn bộ hành tinh khác cộng lại, thường hút hoặc hất văng tiểu hành tinh đi khắp hệ',
        backMarkup: '',
        surfaceMarkup: '',
        coreMarkup:
          '<ellipse class="face-blush face-micro" cx="-26.0" cy="5.0" rx="4.0" ry="2.2" fill="#F28B7D" fill-opacity="0.46" stroke="none"/>' +
          '<ellipse class="face-blush face-micro" cx="26.0" cy="5.0" rx="4.0" ry="2.2" fill="#F28B7D" fill-opacity="0.46" stroke="none"/>' +
          '<path class="face-detail-stroke" fill="none" stroke="#231F1D" stroke-width="2.1" stroke-linecap="round" d="M -24.5 -9.0 Q -18.5 -9.8, -12.0 -6.6"/>' +
          '<path class="face-detail-stroke" fill="none" stroke="#231F1D" stroke-width="2.2" stroke-linecap="round" d="M 12.2 -9.6 Q 18.6 -14.4, 24.8 -10.0"/>' +
          '<g class="eye-group eye-left" data-eye-cx="-18.0" data-eye-cy="0.0" data-blinkable="true" data-gaze-range="1.8">' +
          '<path class="face-sclera" fill="#FFFDF8" stroke="none" d="M -24.0 -4.2 L -12.0 -1.8 C -12.2 2.8, -15.0 5.0, -18.2 4.8 C -21.6 4.6, -24.0 1.6, -24.0 -4.2 Z"/>' +
          '<path class="face-ink" fill="#231F1D" stroke="none" d="M -19.2 -3.2 L -12.6 -1.9 C -12.8 2.0, -14.4 4.0, -16.4 3.9 C -18.4 3.8, -19.4 1.2, -19.2 -3.2 Z"/>' +
          '<circle class="face-highlight" cx="-16.4" cy="-0.3" r="1.25" fill="#FFFDF8"/>' +
          '<path class="face-detail-stroke" fill="none" stroke="#231F1D" stroke-width="2.0" stroke-linecap="round" stroke-linejoin="round" d="M -24.0 -4.2 C -24.0 1.6, -21.6 4.6, -18.2 4.8 C -15.0 5.0, -12.2 2.8, -12.0 -1.8"/>' +
          '<path class="face-stroke" fill="none" stroke="#231F1D" stroke-width="2.8" stroke-linecap="round" d="M -25.0 -4.4 L -11.2 -1.7"/>' +
          '</g>' +
          '<g class="eye-group eye-right" data-eye-cx="18.0" data-eye-cy="0.0" data-blinkable="true" data-gaze-range="1.8">' +
          '<path class="face-sclera" fill="#FFFDF8" stroke="none" d="M 12.0 -2.2 L 24.0 -4.8 C 24.2 1.4, 21.6 4.8, 18.2 5.0 C 14.8 5.2, 12.0 2.6, 12.0 -2.2 Z"/>' +
          '<path class="face-ink" fill="#231F1D" stroke="none" d="M 16.4 -3.2 L 23.0 -4.6 C 23.2 0.4, 21.8 3.4, 19.6 3.6 C 17.6 3.8, 16.2 1.2, 16.4 -3.2 Z"/>' +
          '<circle class="face-highlight" cx="19.8" cy="-1.2" r="1.3" fill="#FFFDF8"/>' +
          '<path class="face-detail-stroke" fill="none" stroke="#231F1D" stroke-width="2.0" stroke-linecap="round" stroke-linejoin="round" d="M 12.0 -2.2 C 12.0 2.6, 14.8 5.2, 18.2 5.0 C 21.6 4.8, 24.2 1.4, 24.0 -4.8"/>' +
          '<path class="face-stroke" fill="none" stroke="#231F1D" stroke-width="2.8" stroke-linecap="round" d="M 11.2 -2.0 L 25.0 -5.0"/>' +
          '</g>' +
          '<g class="mouth-group" data-mouth-cy="6.5">' +
          '<path class="face-teeth" fill="#FFFDF8" stroke="#231F1D" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round" d="M -8.6 6.2 C -2.2 7.4, 4.4 6.4, 11.0 2.0 C 9.8 8.6, 4.2 11.4, -1.6 11.0 C -5.8 10.7, -8.2 8.6, -8.6 6.2 Z"/>' +
          '<path class="face-detail-stroke face-micro" fill="none" stroke="#231F1D" stroke-width="1.5" stroke-linecap="round" d="M 1.6 6.2 L 2.4 10.6"/>' +
          '<path class="face-detail-stroke face-micro" fill="none" stroke="#231F1D" stroke-width="1.6" stroke-linecap="round" d="M 11.6 0.8 C 12.8 1.4, 13.0 2.6, 12.2 3.6"/>' +
          '</g>',
        overlayMarkup: '',
        orbits: [
          {
            id: 'asteroid',
            radius: 82,
            inclinationDeg: 58,
            tiltDeg: -42,
            eccentricity: 0.22,
            speed: 1.25,
            phaseDeg: 28,
            depthScale: 0.25,
            alignTangent: true,
            trackEye: true,
            markup:
              '<path class="jupiter-sling-trail" fill="none" stroke="#F59E0B" stroke-opacity="0.72" stroke-width="2.6" stroke-linecap="round" d="M -9.5 -3.4 Q -17.0 -4.8, -24.5 -2.2"/>' +
              '<path class="jupiter-sling-trail" fill="none" stroke="#FBBF24" stroke-opacity="0.64" stroke-width="2.0" stroke-linecap="round" d="M -9.2 3.2 Q -15.8 4.6, -21.8 2.4"/>' +
              '<path class="jupiter-sling-whoosh char-outer-stroke char-micro" fill="none" stroke="#231F1D" stroke-opacity="0.72" stroke-width="1.6" stroke-linecap="round" d="M -11.5 -7.0 Q -18.5 -8.8, -25.0 -6.4"/>' +
              '<circle class="jupiter-pebble char-micro" cx="-16.5" cy="0.2" r="1.5" fill="#C7BCB2" stroke="#231F1D" stroke-width="1.2"/>' +
              '<circle class="jupiter-pebble char-micro" cx="-22.8" cy="-4.5" r="1.15" fill="#FBBF24" stroke="none"/>' +
              '<path class="jupiter-asteroid-base" fill="#B6A89C" stroke="none" d="M 0.00 -10.30 C 3.38 -9.89, 6.56 -8.70, 8.60 -6.50 C 10.51 -4.45, 10.88 -1.16, 10.40 2.00 C 9.89 5.36, 6.17 8.50, 3.30 10.50 C 0.67 12.33, -4.05 9.95, -7.00 8.70 C -9.76 7.53, -9.76 2.44, -10.40 -0.70 C -11.08 -4.03, -9.05 -6.52, -6.80 -8.50 C -4.40 -10.61, -3.48 -10.72, 0.00 -10.30 Z"/>' +
              '<path class="jupiter-asteroid-shade" fill="#8A7C72" stroke="none" d="M 10.20 1.30 C 9.60 5.30, 6.10 8.40, 3.20 10.20 C 0.80 11.70, -2.80 10.30, -5.40 8.90 C 0.20 7.90, 5.80 5.10, 10.20 1.30 Z"/>' +
              '<path class="jupiter-asteroid-hi" fill="#DCD2C8" fill-opacity="0.86" stroke="none" d="M -7.80 -6.50 C -5.20 -8.90, -2.00 -9.70, 2.20 -9.00 C -1.80 -7.60, -5.00 -6.40, -7.80 -6.50 Z"/>' +
              '<ellipse class="jupiter-asteroid-crater" cx="0.0" cy="-3.7" rx="3.2" ry="2.2" transform="rotate(-14 0 -3.7)" fill="#8A7C72" stroke="#5E544C" stroke-width="1.2"/>' +
              '<circle class="jupiter-asteroid-crater" cx="6.2" cy="1.9" r="2.1" fill="#8A7C72" stroke="#5E544C" stroke-width="1.1"/>' +
              '<circle class="jupiter-asteroid-crater char-micro" cx="-5.2" cy="-0.3" r="1.4" fill="#8A7C72" stroke="none"/>' +
              '<path class="jupiter-asteroid-outline" fill="none" stroke="#231F1D" stroke-width="1.65" stroke-linecap="round" stroke-linejoin="round" d="M 0.00 -10.30 C 3.38 -9.89, 6.56 -8.70, 8.60 -6.50 C 10.51 -4.45, 10.88 -1.16, 10.40 2.00 C 9.89 5.36, 6.17 8.50, 3.30 10.50 C 0.67 12.33, -4.05 9.95, -7.00 8.70 C -9.76 7.53, -9.76 2.44, -10.40 -0.70 C -11.08 -4.03, -9.05 -6.52, -6.80 -8.50 C -4.40 -10.61, -3.48 -10.72, 0.00 -10.30 Z"/>',
          },
        ],
        badgeMarkup: '',
      },
      'jupiter/bruised': {
        id: 'jupiter/bruised',
        planet: 'jupiter',
        label: 'Comet Impact Scar',
        labelVi: 'Sẹo Sao Chổi Shoemaker-Levy 9',
        astronomyNote: 'Năm 1994 sao chổi Shoemaker-Levy 9 đâm thẳng vào Sao Mộc để lại chuỗi vết sẹo khổng lồ — tấm khiên hứng đạn cho Trái Đất',
        backMarkup: '',
        surfaceMarkup:
          '<g class="jupiter-bruise-group">' +
          '<path class="jupiter-bruise-halo" fill="#A78BFA" fill-opacity="0.28" stroke="none" d="M 93.96 88.50 C 94.27 91.37, 93.18 94.58, 90.97 96.44 C 88.24 98.74, 84.47 99.86, 80.92 99.47 C 77.57 99.11, 74.51 97.06, 72.41 94.45 C 70.44 92.00, 68.86 88.61, 69.74 85.59 C 70.68 82.39, 73.76 79.91, 76.95 78.91 C 80.90 77.66, 85.52 77.44, 89.14 79.48 C 92.17 81.18, 93.58 85.04, 93.96 88.50 Z"/>' +
          '<path class="jupiter-bruise-core" fill="#7E5AA6" fill-opacity="0.52" stroke="none" d="M 90.84 90.18 C 90.59 92.74, 87.97 94.69, 85.57 95.59 C 82.76 96.64, 79.31 97.01, 76.75 95.44 C 74.42 94.02, 73.12 90.85, 73.41 88.13 C 73.70 85.39, 75.65 82.63, 78.21 81.59 C 80.95 80.47, 84.40 81.00, 86.85 82.67 C 89.24 84.29, 91.12 87.30, 90.84 90.18 Z"/>' +
          '</g>',
        coreMarkup:
          '<ellipse class="face-blush face-micro" cx="25.8" cy="4.8" rx="4.0" ry="2.2" fill="#F28B7D" fill-opacity="0.42" stroke="none"/>' +
          '<path class="face-detail-stroke" fill="none" stroke="#231F1D" stroke-width="2.1" stroke-linecap="round" d="M -24.6 -10.2 Q -18.5 -8.2, -12.8 -10.6"/>' +
          '<g class="eye-group eye-left" data-eye-cx="-18.5" data-eye-cy="-1.8" data-blinkable="false" data-gaze-range="0">' +
          '<path class="face-stroke" fill="none" stroke="#231F1D" stroke-width="3.0" stroke-linecap="round" stroke-linejoin="round" d="M -23.5 -6.2 L -13.5 -1.8 L -23.5 2.6"/>' +
          '<path class="face-detail-stroke face-micro" fill="none" stroke="#231F1D" stroke-width="1.6" stroke-linecap="round" d="M -22.6 5.8 Q -18.0 7.6, -13.6 5.6"/>' +
          '</g>' +
          '<path class="face-detail-stroke" fill="none" stroke="#231F1D" stroke-width="2.2" stroke-linecap="round" d="M 12.2 -9.4 Q 18.4 -12.4, 24.4 -9.0"/>' +
          '<g class="eye-group eye-right" data-eye-cx="18.0" data-eye-cy="0.5" data-blinkable="true" data-gaze-range="1.8">' +
          '<path class="face-sclera" fill="#FFFDF8" stroke="none" d="M 11.8 -3.0 L 24.4 -3.8 C 24.4 1.8, 21.8 4.8, 18.0 4.8 C 14.4 4.8, 11.8 2.0, 11.8 -3.0 Z"/>' +
          '<path class="face-ink" fill="#231F1D" stroke="none" d="M 16.6 -3.3 L 23.2 -3.7 C 23.2 0.8, 21.6 3.5, 19.6 3.5 C 17.6 3.5, 16.4 0.8, 16.6 -3.3 Z"/>' +
          '<circle class="face-highlight" cx="19.8" cy="-0.8" r="1.25" fill="#FFFDF8"/>' +
          '<path class="face-detail-stroke" fill="none" stroke="#231F1D" stroke-width="2.0" stroke-linecap="round" stroke-linejoin="round" d="M 11.8 -3.0 C 11.8 2.0, 14.4 4.8, 18.0 4.8 C 21.8 4.8, 24.4 1.8, 24.4 -3.8"/>' +
          '<path class="face-stroke" fill="none" stroke="#231F1D" stroke-width="2.8" stroke-linecap="round" d="M 11.0 -2.9 L 25.2 -3.9"/>' +
          '</g>' +
          '<g class="mouth-group" data-mouth-cy="5.2">' +
          '<path class="face-stroke" fill="none" stroke="#231F1D" stroke-width="2.7" stroke-linecap="round" stroke-linejoin="round" d="M -7.6 6.0 C -1.8 7.0, 4.6 5.6, 11.0 1.2"/>' +
          '<path class="face-detail-stroke face-micro" fill="none" stroke="#231F1D" stroke-width="1.6" stroke-linecap="round" d="M 10.2 -0.2 C 11.8 0.4, 12.2 1.8, 11.4 3.0"/>' +
          '<path class="face-detail-stroke face-micro" fill="none" stroke="#231F1D" stroke-width="1.5" stroke-linecap="round" d="M -2.2 10.2 Q 0.4 10.8, 2.8 10.0"/>' +
          '</g>',
        overlayMarkup:
          '<g class="jupiter-bandaid-group">' +
          '<path class="jupiter-bandaid-back" fill="#FFFDF8" stroke="#231F1D" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" d="M 118.58 62.48 L 133.22 70.93 C 135.04 71.98, 135.66 74.31, 134.61 76.12 C 133.56 77.94, 131.24 78.57, 129.42 77.52 L 114.78 69.07 C 112.96 68.02, 112.34 65.69, 113.39 63.88 C 114.44 62.06, 116.76 61.43, 118.58 62.48 Z"/>' +
          '<circle class="jupiter-bandaid-dot char-micro" cx="116.4" cy="65.6" r="0.7" fill="#C8BDAE"/>' +
          '<circle class="jupiter-bandaid-dot char-micro" cx="131.6" cy="74.4" r="0.7" fill="#C8BDAE"/>' +
          '<path class="jupiter-bandaid-front" fill="#FFFDF8" stroke="#231F1D" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" d="M 114.31 70.85 L 130.12 62.44 C 131.97 61.46, 134.27 62.16, 135.26 64.01 C 136.24 65.87, 135.54 68.17, 133.69 69.15 L 117.88 77.56 C 116.03 78.54, 113.73 77.84, 112.74 75.99 C 111.76 74.13, 112.46 71.83, 114.31 70.85 Z"/>' +
          '<path class="jupiter-bandaid-pad" fill="#E2D6C3" stroke="none" d="M 121.84 67.64 L 123.25 66.89 C 124.76 66.08, 126.64 66.66, 127.44 68.17 C 128.25 69.68, 127.67 71.56, 126.16 72.36 L 124.75 73.11 C 123.24 73.92, 121.36 73.34, 120.56 71.83 C 119.75 70.32, 120.33 68.44, 121.84 67.64 Z"/>' +
          '<circle class="jupiter-bandaid-dot char-micro" cx="115.6" cy="74.4" r="0.7" fill="#C8BDAE"/>' +
          '<circle class="jupiter-bandaid-dot char-micro" cx="132.4" cy="65.6" r="0.7" fill="#C8BDAE"/>' +
          '<circle class="jupiter-bandaid-dot char-micro" cx="123.2" cy="68.8" r="0.6" fill="#A69986"/>' +
          '<circle class="jupiter-bandaid-dot char-micro" cx="125.4" cy="69.8" r="0.6" fill="#A69986"/>' +
          '<circle class="jupiter-bandaid-dot char-micro" cx="122.6" cy="70.8" r="0.6" fill="#A69986"/>' +
          '<circle class="jupiter-bandaid-dot char-micro" cx="124.8" cy="71.6" r="0.6" fill="#A69986"/>' +
          '</g>',
        badgeMarkup: '',
      },
    },
  };
});

(function (root, factory) {
  'use strict';
  const pack = factory();
  if (typeof module === 'object' && module.exports) {
    module.exports = pack;
  }
  if (root) {
    root.SolarPlanetPacks = root.SolarPlanetPacks || {};
    root.SolarPlanetPacks[pack.planet] = pack;
  }
})(typeof globalThis !== 'undefined' ? globalThis : this, function () {
  'use strict';
  return {
    planet: 'saturn',
    primary: 'saturn/icy-rings',
    alt: 'saturn/hexagon',
    expressions: {
      'saturn/icy-rings': {
        id: 'saturn/icy-rings',
        planet: 'saturn',
        label: 'Icy Crystal Rings & Moons',
        labelVi: 'Vành Đai Băng & Mặt Trăng',
        astronomyNote: 'Vành đai Sao Thổ cấu tạo từ hàng tỷ mảnh băng tinh thể lấp lánh, cùng mặt trăng Titan vàng cam và Enceladus băng xanh xoay quanh',
        backMarkup:
          '<g class="saturn-ring-glimmer">' +
          '<path class="saturn-ring-aura-back" fill="none" stroke="#93E5FF" stroke-width="10.0" stroke-opacity="0.30" stroke-linecap="round" stroke-linejoin="round" d="M 28.42 140.50 A 79 19.38 -26.7 0 1 169.58 69.50"/>' +
          '<path class="saturn-ring-gold-back" fill="none" stroke="#FDE68A" stroke-width="4.5" stroke-opacity="0.40" stroke-linecap="round" stroke-linejoin="round" d="M 28.42 140.50 A 79 19.38 -26.7 0 1 169.58 69.50"/>' +
          '</g>',
        surfaceMarkup:
          '<path class="saturn-ring-shine char-micro" fill="#E0F7FF" fill-opacity="0.22" stroke="none" d="M 42.0 101.0 C 68.0 99.5, 102.0 102.5, 134.0 100.0 C 146.0 99.0, 153.0 100.0, 158.0 101.5 L 158.0 110.5 C 134.0 108.5, 102.0 111.0, 72.0 109.5 C 56.0 108.5, 46.0 109.5, 42.0 110.5 Z"/>' +
          '<path class="saturn-ring-shine char-micro" fill="#E0F7FF" fill-opacity="0.22" stroke="none" d="M 44.0 131.0 C 70.0 129.5, 104.0 132.5, 136.0 130.0 C 146.0 129.2, 153.0 130.2, 158.0 131.2 L 158.0 138.5 C 134.0 137.0, 102.0 139.2, 72.0 137.8 C 58.0 137.0, 48.0 137.8, 44.0 138.5 Z"/>',
        coreMarkup:
          '<ellipse class="face-blush face-micro" cx="-26.2" cy="4.2" rx="4.6" ry="2.6" fill="#F28B7D" fill-opacity="0.54" stroke="none"/>' +
          '<ellipse class="face-blush face-micro" cx="26.2" cy="4.2" rx="4.6" ry="2.6" fill="#F28B7D" fill-opacity="0.54" stroke="none"/>' +
          '<g class="eye-group eye-left" data-eye-cx="-18.4" data-eye-cy="-2.0" data-blinkable="false" data-gaze-range="0">' +
          '<path class="face-stroke" fill="none" stroke="#231F1D" stroke-width="2.8" stroke-linecap="round" stroke-linejoin="round" d="M -24.0 0.2 C -21.4 -6.0, -15.4 -6.0, -12.8 0.2"/>' +
          '<path class="face-detail-stroke face-micro" fill="none" stroke="#231F1D" stroke-width="1.8" stroke-linecap="round" d="M -24.6 1.6 Q -26.8 0.8, -28.0 -0.8"/>' +
          '</g>' +
          '<g class="eye-group eye-right" data-eye-cx="18.4" data-eye-cy="-2.0" data-blinkable="false" data-gaze-range="0">' +
          '<path class="face-stroke" fill="none" stroke="#231F1D" stroke-width="2.8" stroke-linecap="round" stroke-linejoin="round" d="M 12.8 0.2 C 15.4 -6.0, 21.4 -6.0, 24.0 0.2"/>' +
          '<path class="face-detail-stroke face-micro" fill="none" stroke="#231F1D" stroke-width="1.8" stroke-linecap="round" d="M 24.6 1.6 Q 26.8 0.8, 28.0 -0.8"/>' +
          '</g>' +
          '<g class="mouth-group" data-mouth-cy="4.5">' +
          '<path class="face-stroke" fill="none" stroke="#231F1D" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round" d="M -7.6 2.2 C -6.6 7.0, -1.3 7.0, 0 3.0 C 1.3 7.0, 6.6 7.0, 7.6 2.2"/>' +
          '</g>',
        overlayMarkup:
          '<g class="saturn-ring-glimmer">' +
          '<path class="saturn-ring-aura-front" fill="none" stroke="#93E5FF" stroke-width="8.5" stroke-opacity="0.26" stroke-linecap="round" stroke-linejoin="round" d="M 169.58 69.50 A 79 19.38 -26.7 0 1 28.42 140.50"/>' +
          '<path class="saturn-ring-sheen" fill="none" stroke="#FFFDF8" stroke-width="1.8" stroke-opacity="0.90" stroke-linecap="round" d="M 174.96 70.02 A 84.4 20.71 -26.7 0 1 171.67 77.88"/>' +
          '<path class="saturn-ring-sheen" fill="none" stroke="#FFFDF8" stroke-width="1.8" stroke-opacity="0.90" stroke-linecap="round" d="M 148.88 99.13 A 84.4 20.71 -26.7 0 1 97.72 128.60"/>' +
          '<path class="saturn-ring-sheen" fill="none" stroke="#FFFDF8" stroke-width="1.8" stroke-opacity="0.90" stroke-linecap="round" d="M 39.99 146.96 A 84.4 20.71 -26.7 0 1 25.63 145.13"/>' +
          '<path class="saturn-frost-glint char-micro" fill="none" stroke="#7DD3FC" stroke-width="1.5" stroke-linecap="round" d="M 173.30 71.13 L 179.10 72.69"/>' +
          '<path class="saturn-frost-glint char-micro" fill="none" stroke="#7DD3FC" stroke-width="1.5" stroke-linecap="round" d="M 175.42 69.01 L 176.98 74.81"/>' +
          '<path class="saturn-frost-glint char-micro" fill="none" stroke="#7DD3FC" stroke-width="1.5" stroke-linecap="round" d="M 178.32 69.79 L 174.08 74.03"/>' +
          '<path class="saturn-frost-glint char-micro" fill="none" stroke="#7DD3FC" stroke-width="1.5" stroke-linecap="round" d="M 24.20 146.67 L 29.62 148.13"/>' +
          '<path class="saturn-frost-glint char-micro" fill="none" stroke="#7DD3FC" stroke-width="1.5" stroke-linecap="round" d="M 26.18 144.69 L 27.64 150.11"/>' +
          '<path class="saturn-frost-glint char-micro" fill="none" stroke="#7DD3FC" stroke-width="1.5" stroke-linecap="round" d="M 28.89 145.42 L 24.93 149.38"/>' +
          '</g>' +
          '<circle class="saturn-ice-bead" cx="173.27" cy="76.43" r="2.3" fill="#93E5FF" stroke="#231F1D" stroke-width="1.7"/>' +
          '<circle class="saturn-ice-glint char-micro" cx="172.57" cy="75.71" r="0.7" fill="#FFFDF8" stroke="none"/>' +
          '<circle class="saturn-ice-bead" cx="26.33" cy="146.43" r="2.2" fill="#E8FBFF" stroke="#231F1D" stroke-width="1.7"/>',
        orbits: [
          {
            id: 'ring-ice-a',
            cx: 99,
            cy: 105,
            radius: 73.5,
            ry: 18.03,
            tiltDeg: -26.7,
            speed: 1.52,
            phaseDeg: 18,
            depthScale: 0.18,
            selfSpinDeg: 45,
            markup:
              '<path class="saturn-ice-chip" fill="#E8FBFF" stroke="none" d="M -2.37 3.45 L -2.42 -1.66 L 2.33 -3.51 L 2.38 1.60 Z"/>' +
              '<path class="saturn-ice-facet char-micro" fill="#93E5FF" stroke="none" d="M -2.37 3.45 L 2.38 1.60 L 2.33 -3.51 Z"/>' +
              '<path class="saturn-ice-outline" fill="none" stroke="#231F1D" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" d="M -2.37 3.45 L -2.42 -1.66 L 2.33 -3.51 L 2.38 1.60 Z"/>',
          },
          {
            id: 'ring-ice-b',
            cx: 99,
            cy: 105,
            radius: 84.0,
            ry: 20.61,
            tiltDeg: -26.7,
            speed: 1.12,
            phaseDeg: 130,
            depthScale: 0.18,
            selfSpinDeg: -35,
            markup:
              '<path class="saturn-ice-chip" fill="#E8FBFF" stroke="none" d="M -3.91 1.40 L -0.95 -2.77 L 3.99 -1.48 L 1.03 2.69 Z"/>' +
              '<path class="saturn-ice-facet char-micro" fill="#93E5FF" stroke="none" d="M -3.91 1.40 L 1.03 2.69 L 3.99 -1.48 Z"/>' +
              '<path class="saturn-ice-outline" fill="none" stroke="#231F1D" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" d="M -3.91 1.40 L -0.95 -2.77 L 3.99 -1.48 L 1.03 2.69 Z"/>',
          },
        ],
        badgeMarkup: '',
      },
      'saturn/hexagon': {
        id: 'saturn/hexagon',
        planet: 'saturn',
        label: 'North Pole Hexagon',
        labelVi: 'Bão Lục Giác Cực Bắc',
        astronomyNote: 'Cực Bắc Sao Thổ có dòng tia khí quyển kỳ lạ tạo xoáy bão hình lục giác đều khổng lồ',
        backMarkup: '',
        surfaceMarkup:
          '<path class="saturn-pole-tint char-micro" fill="#BAE6FD" fill-opacity="0.28" stroke="none" d="M 68.0 49.0 L 132.0 49.0 L 132.0 60.0 C 118.0 58.6, 109.0 61.2, 100.0 60.4 C 91.0 59.6, 82.0 61.2, 68.0 59.8 Z"/>',
        coreMarkup:
          '<ellipse class="face-blush face-micro" cx="-26.2" cy="4.8" rx="4.2" ry="2.3" fill="#F28B7D" fill-opacity="0.44" stroke="none"/>' +
          '<ellipse class="face-blush face-micro" cx="26.2" cy="4.8" rx="4.2" ry="2.3" fill="#F28B7D" fill-opacity="0.44" stroke="none"/>' +
          '<path class="face-detail-stroke" fill="none" stroke="#231F1D" stroke-width="2.1" stroke-linecap="round" d="M -24.2 -8.8 Q -18.2 -11.4, -12.4 -8.4"/>' +
          '<path class="face-detail-stroke" fill="none" stroke="#231F1D" stroke-width="2.1" stroke-linecap="round" d="M 12.4 -9.0 Q 18.2 -12.4, 24.2 -9.0"/>' +
          '<g class="eye-group eye-left" data-eye-cx="-18.0" data-eye-cy="0.0" data-blinkable="true" data-gaze-range="1.8">' +
          '<path class="face-sclera" fill="#FFFDF8" stroke="none" d="M -24.6 -4.0 L -11.8 -2.5 C -12.2 4.8, -24.2 4.8, -24.6 -4.0 Z"/>' +
          '<circle class="face-ink" cx="-17.6" cy="-0.4" r="3.6" fill="#231F1D"/>' +
          '<circle class="face-highlight" cx="-18.8" cy="-1.6" r="1.3" fill="#FFFDF8"/>' +
          '<path class="face-detail-stroke" fill="none" stroke="#231F1D" stroke-width="2.0" stroke-linecap="round" stroke-linejoin="round" d="M -24.5 -3.8 C -24.0 4.6, -12.4 4.6, -12.0 -2.5"/>' +
          '<path class="face-stroke" fill="none" stroke="#231F1D" stroke-width="2.8" stroke-linecap="round" d="M -25.6 -4.2 L -11.0 -2.4"/>' +
          '</g>' +
          '<g class="eye-group eye-right" data-eye-cx="18.0" data-eye-cy="0.0" data-blinkable="true" data-gaze-range="1.8">' +
          '<path class="face-sclera" fill="#FFFDF8" stroke="none" d="M 11.8 -2.5 L 24.6 -4.0 C 24.2 4.8, 12.2 4.8, 11.8 -2.5 Z"/>' +
          '<circle class="face-ink" cx="17.6" cy="-0.4" r="3.6" fill="#231F1D"/>' +
          '<circle class="face-highlight" cx="16.4" cy="-1.6" r="1.3" fill="#FFFDF8"/>' +
          '<path class="face-detail-stroke" fill="none" stroke="#231F1D" stroke-width="2.0" stroke-linecap="round" stroke-linejoin="round" d="M 12.0 -2.5 C 12.4 4.6, 24.0 4.6, 24.5 -3.8"/>' +
          '<path class="face-stroke" fill="none" stroke="#231F1D" stroke-width="2.8" stroke-linecap="round" d="M 11.0 -2.4 L 25.6 -4.2"/>' +
          '</g>' +
          '<g class="mouth-group" data-mouth-cy="5.0">' +
          '<path class="face-stroke" fill="none" stroke="#231F1D" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round" d="M -7.4 3.4 C -6.2 7.4, -1.3 7.4, 0 3.6 C 1.3 7.6, 6.8 7.6, 9.2 2.4"/>' +
          '<path class="face-detail-stroke face-micro" fill="none" stroke="#231F1D" stroke-width="1.7" stroke-linecap="round" d="M 8.4 1.2 Q 10.0 1.9, 10.4 3.5"/>' +
          '</g>',
        overlayMarkup:
          '<g class="saturn-hex-crown">' +
          '<path class="saturn-hex-facet-left" fill="#BAE6FD" stroke="none" d="M 80.8 35.2 L 90.4 43.6 L 91.4 49.4 L 83.0 42.2 Z"/>' +
          '<path class="saturn-hex-facet-center" fill="#FDE68A" stroke="none" d="M 90.4 43.6 L 109.6 43.6 L 108.6 49.4 Q 100.0 48.8, 91.4 49.4 Z"/>' +
          '<path class="saturn-hex-facet-right" fill="#BAE6FD" stroke="none" d="M 109.6 43.6 L 119.2 35.2 L 117.0 42.2 L 108.6 49.4 Z"/>' +
          '<path class="saturn-hex-top-gold" fill="#FDE68A" stroke="none" d="M 90.4 26.8 L 109.6 26.8 L 119.2 35.2 L 109.6 43.6 L 90.4 43.6 L 80.8 35.2 Z"/>' +
          '<path class="saturn-hex-top-ice" fill="#BAE6FD" stroke="none" d="M 92.8 29.2 L 107.2 29.2 L 114.6 35.2 L 107.2 41.2 L 92.8 41.2 L 85.4 35.2 Z"/>' +
          '<path class="saturn-hex-top-ring char-micro" fill="none" stroke="#FDE68A" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" d="M 95.0 31.2 L 105.0 31.2 L 110.2 35.2 L 105.0 39.2 L 95.0 39.2 L 89.8 35.2 Z"/>' +
          '<path class="saturn-hex-swirl char-micro" fill="none" stroke="#231F1D" stroke-width="1.9" stroke-linecap="round" d="M 100.40 35.77 C 100.37 36.04, 99.56 36.35, 98.71 36.13 C 97.86 35.91, 97.25 35.11, 97.99 34.43 C 98.73 33.74, 100.84 33.35, 102.57 33.90 C 104.29 34.45, 105.21 35.95, 103.96 37.15 C 102.72 38.35, 99.34 39.00, 96.60 38.23 C 93.86 37.47, 92.30 35.31, 93.82 33.53"/>' +
          '<path class="saturn-hex-outline" fill="none" stroke="#231F1D" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" d="M 90.4 26.8 L 109.6 26.8 L 119.2 35.2 L 109.6 43.6 L 90.4 43.6 L 80.8 35.2 Z"/>' +
          '<path class="saturn-hex-base-outline" fill="none" stroke="#231F1D" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" d="M 80.8 35.2 L 83.0 42.2 L 91.4 49.4 Q 100.0 48.8, 108.6 49.4 L 117.0 42.2 L 119.2 35.2"/>' +
          '<path class="saturn-hex-rib char-micro" fill="none" stroke="#231F1D" stroke-width="1.8" stroke-linecap="round" d="M 90.4 43.6 L 91.4 49.4"/>' +
          '<path class="saturn-hex-rib char-micro" fill="none" stroke="#231F1D" stroke-width="1.8" stroke-linecap="round" d="M 109.6 43.6 L 108.6 49.4"/>' +
          '<path class="char-outer-stroke char-micro" fill="none" stroke="#231F1D" stroke-width="1.8" stroke-linecap="round" d="M 79.4 29.8 Q 76.2 31.8, 76.8 35.2"/>' +
          '<path class="char-outer-stroke char-micro" fill="none" stroke="#231F1D" stroke-width="1.8" stroke-linecap="round" d="M 120.6 29.8 Q 123.8 31.8, 123.2 35.2"/>' +
          '</g>',
        badgeMarkup: '',
      },
    },
  };
});

(function (root, factory) {
  'use strict';
  const pack = factory();
  if (typeof module === 'object' && module.exports) {
    module.exports = pack;
  }
  if (root) {
    root.SolarPlanetPacks = root.SolarPlanetPacks || {};
    root.SolarPlanetPacks[pack.planet] = pack;
  }
})(typeof globalThis !== 'undefined' ? globalThis : this, function () {
  'use strict';
  return {
    planet: 'uranus',
    primary: 'uranus/frozen-roll',
    alt: 'uranus/stink-puff',
    expressions: {
      'uranus/frozen-roll': {
        id: 'uranus/frozen-roll',
        planet: 'uranus',
        label: 'Frozen Roll (-224°C)',
        labelVi: 'Lạnh Cóng Nằm Ngang',
        astronomyNote: 'Thiên Vương Tinh nghiêng trục 98° nằm lăn ngang và giữ kỷ lục lạnh nhất hệ Mặt Trời tới −224°C',
        backMarkup: '',
        surfaceMarkup:
          '<path class="uranus-frost-wash" fill="#E8F8FF" fill-opacity="0.45" stroke="none" d="M 42 40 L 158 40 L 158 160 L 42 160 Z"/>' +
          '<path class="uranus-frost-rim" fill="#99E2FA" fill-opacity="0.30" stroke="none" d="M 118 44 C 138 62, 142 96, 132 126 S 104 154, 72 154 L 72 162 L 158 162 L 158 44 Z"/>' +
          '<g class="uranus-frost-aura">' +
          '<g class="uranus-frost-glint char-micro" fill="none" stroke="#FFFDF8" stroke-opacity="0.92" stroke-width="1.7" stroke-linecap="round">' +
          '<path d="M 126.0 64.2 L 126.0 71.8"/>' +
          '<path d="M 122.7 66.1 L 129.3 69.9"/>' +
          '<path d="M 122.7 69.9 L 129.3 66.1"/>' +
          '</g>' +
          '<circle class="uranus-frost-glint char-micro" cx="136.5" cy="87.5" r="1.8" fill="#FFFDF8" fill-opacity="0.90" stroke="none"/>' +
          '</g>',
        coreMarkup:
          '<ellipse class="face-blush face-micro" cx="-26.0" cy="5.2" rx="4.4" ry="2.5" fill="#67C9F5" fill-opacity="0.72" stroke="none"/>' +
          '<ellipse class="face-blush face-micro" cx="26.0" cy="5.2" rx="4.4" ry="2.5" fill="#67C9F5" fill-opacity="0.72" stroke="none"/>' +
          '<path class="face-detail-stroke face-micro" fill="none" stroke="#231F1D" stroke-width="1.8" stroke-linecap="round" d="M -23.0 -9.8 Q -18.2 -8.2, -13.6 -9.8"/>' +
          '<path class="face-detail-stroke face-micro" fill="none" stroke="#231F1D" stroke-width="1.8" stroke-linecap="round" d="M 13.6 -9.8 Q 18.2 -8.2, 23.0 -9.8"/>' +
          '<g class="eye-group eye-left" data-eye-cx="-18.3" data-eye-cy="-2.2" data-blinkable="false" data-gaze-range="0">' +
          '<path class="face-stroke" fill="none" stroke="#231F1D" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round" d="M -23.4 -6.4 L -13.2 -2.2 L -23.4 2.0"/>' +
          '</g>' +
          '<g class="eye-group eye-right" data-eye-cx="18.3" data-eye-cy="-2.2" data-blinkable="false" data-gaze-range="0">' +
          '<path class="face-stroke" fill="none" stroke="#231F1D" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round" d="M 23.4 -6.4 L 13.2 -2.2 L 23.4 2.0"/>' +
          '</g>' +
          '<g class="mouth-group" data-mouth-cy="6.2">' +
          '<path class="face-stroke" fill="none" stroke="#231F1D" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round" d="M -9.0 6.2 C -7.0 3.0, -5.0 3.0, -3.0 6.2 S 1.0 9.4, 3.0 6.2 S 7.0 3.0, 9.0 6.2"/>' +
          '</g>',
        overlayMarkup:
          '<g class="uranus-pillow-group">' +
          '<path class="uranus-pillow-fill" fill="#F0FAFF" stroke="none" d="M 34.0 149.0 C 31.0 142.0, 37.0 135.0, 45.0 138.0 C 50.0 132.0, 58.0 132.0, 62.0 137.0 C 68.0 134.0, 75.0 137.0, 77.0 143.0 C 82.0 145.0, 82.0 154.0, 76.0 156.0 C 71.0 163.0, 63.0 163.0, 58.0 160.0 C 52.0 164.0, 43.0 163.0, 38.0 158.0 C 32.0 156.0, 31.0 152.0, 34.0 149.0 Z"/>' +
          '<path class="uranus-pillow-shade" fill="#CBEBFB" stroke="none" d="M 36.0 154.0 C 42.0 157.5, 50.0 158.0, 57.0 155.8 C 64.0 157.8, 72.0 156.5, 77.0 151.5 C 78.5 153.8, 77.5 155.2, 76.0 156.0 C 71.0 163.0, 63.0 163.0, 58.0 160.0 C 52.0 164.0, 43.0 163.0, 38.0 158.0 C 35.5 157.0, 34.8 155.6, 36.0 154.0 Z"/>' +
          '<path class="uranus-pillow-crease char-micro" fill="none" stroke="#99D3EE" stroke-width="1.8" stroke-linecap="round" d="M 41.0 148.5 C 44.0 151.0, 48.0 151.0, 50.8 148.8"/>' +
          '<path class="uranus-pillow-outline" fill="none" stroke="#231F1D" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round" d="M 34.0 149.0 C 31.0 142.0, 37.0 135.0, 45.0 138.0 C 50.0 132.0, 58.0 132.0, 62.0 137.0 C 68.0 134.0, 75.0 137.0, 77.0 143.0 C 82.0 145.0, 82.0 154.0, 76.0 156.0 C 71.0 163.0, 63.0 163.0, 58.0 160.0 C 52.0 164.0, 43.0 163.0, 38.0 158.0 C 32.0 156.0, 31.0 152.0, 34.0 149.0 Z"/>' +
          '</g>' +
          '<g class="uranus-breath-group">' +
          '<path class="uranus-breath-puff" fill="#E0F7FF" stroke="none" d="M 19.0 101.2 C 15.2 97.4, 21.6 89.8, 27.2 93.4 C 30.8 89.6, 37.2 93.0, 36.0 98.4 C 38.8 102.6, 34.8 108.4, 29.6 106.2 C 25.0 109.8, 19.6 108.4, 19.0 101.2 Z"/>' +
          '<path class="uranus-breath-shade" fill="#BCEBFF" stroke="none" d="M 20.4 103.6 C 23.6 106.0, 27.2 105.8, 29.6 104.0 C 32.0 105.2, 34.6 104.2, 35.8 102.0 C 35.6 105.6, 32.8 107.6, 29.6 106.2 C 25.2 109.6, 20.8 108.4, 20.4 103.6 Z"/>' +
          '<path class="uranus-breath-puff-outline" fill="none" stroke="#231F1D" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" d="M 19.0 101.2 C 15.2 97.4, 21.6 89.8, 27.2 93.4 C 30.8 89.6, 37.2 93.0, 36.0 98.4 C 38.8 102.6, 34.8 108.4, 29.6 106.2 C 25.0 109.8, 19.6 108.4, 19.0 101.2 Z"/>' +
          '<path class="uranus-breath-curl char-micro" fill="none" stroke="#7CCDF0" stroke-width="1.8" stroke-linecap="round" d="M 24.4 98.4 C 26.8 96.4, 30.4 97.4, 30.2 100.2 C 30.0 102.4, 27.0 103.0, 26.0 101.4"/>' +
          '<circle class="uranus-breath-dot" cx="41.6" cy="99.6" r="3.0" fill="#E0F7FF" stroke="#231F1D" stroke-width="2.0"/>' +
          '<circle class="uranus-breath-dot-micro char-micro" cx="46.2" cy="99.8" r="1.4" fill="#E0F7FF" stroke="#231F1D" stroke-width="1.5"/>' +
          '<path class="char-outer-stroke char-micro" fill="none" stroke="#231F1D" stroke-width="1.8" stroke-linecap="round" d="M 23.6 86.2 C 27.0 84.4, 31.0 84.4, 34.4 86.2"/>' +
          '<path class="char-outer-stroke char-micro" fill="none" stroke="#231F1D" stroke-width="1.8" stroke-linecap="round" d="M 24.0 113.4 C 27.2 115.2, 31.2 115.2, 34.6 113.4"/>' +
          '</g>',
        badgeMarkup: '',
      },
      'uranus/stink-puff': {
        id: 'uranus/stink-puff',
        planet: 'uranus',
        label: 'H2S Stink Cloud',
        labelVi: 'Xì Khí Trứng Thối H₂S',
        astronomyNote: 'Mây tầng trên của Thiên Vương Tinh chứa khí Hydro Sulfua (H₂S) có mùi trứng thối đặc trưng',
        backMarkup: '',
        surfaceMarkup:
          '<ellipse class="uranus-shy-halo" cx="72" cy="79" rx="11" ry="9" fill="#F29CC8" fill-opacity="0.22" stroke="none"/>' +
          '<ellipse class="uranus-shy-halo" cx="72" cy="121" rx="11" ry="9" fill="#F29CC8" fill-opacity="0.22" stroke="none"/>',
        coreMarkup:
          '<ellipse class="face-blush face-micro" cx="-24.8" cy="5.0" rx="4.6" ry="2.6" fill="#F28B7D" fill-opacity="0.56" stroke="none"/>' +
          '<ellipse class="face-blush face-micro" cx="24.8" cy="5.0" rx="4.6" ry="2.6" fill="#F28B7D" fill-opacity="0.56" stroke="none"/>' +
          '<path class="face-detail-stroke face-micro" fill="none" stroke="#231F1D" stroke-width="1.6" stroke-linecap="round" d="M -27.0 3.6 L -24.8 6.2"/>' +
          '<path class="face-detail-stroke face-micro" fill="none" stroke="#231F1D" stroke-width="1.6" stroke-linecap="round" d="M -23.6 3.6 L -21.4 6.2"/>' +
          '<path class="face-detail-stroke face-micro" fill="none" stroke="#231F1D" stroke-width="1.6" stroke-linecap="round" d="M 23.6 3.6 L 21.4 6.2"/>' +
          '<path class="face-detail-stroke face-micro" fill="none" stroke="#231F1D" stroke-width="1.6" stroke-linecap="round" d="M 27.0 3.6 L 24.8 6.2"/>' +
          '<path class="face-detail-stroke" fill="none" stroke="#231F1D" stroke-width="2.0" stroke-linecap="round" d="M -22.2 -10.2 Q -17.6 -12.0, -13.2 -9.4"/>' +
          '<path class="face-detail-stroke" fill="none" stroke="#231F1D" stroke-width="2.0" stroke-linecap="round" d="M 13.2 -9.0 Q 17.8 -11.4, 22.4 -9.4"/>' +
          '<g class="eye-group eye-left" data-eye-cx="-17.8" data-eye-cy="-2.2" data-blinkable="true" data-gaze-range="2.4">' +
          '<circle class="face-ink" cx="-17.8" cy="-2.2" r="3.9" fill="#231F1D"/>' +
          '<circle class="face-highlight" cx="-19.2" cy="-3.4" r="1.25" fill="#FFFDF8"/>' +
          '</g>' +
          '<g class="eye-group eye-right" data-eye-cx="17.8" data-eye-cy="-2.2" data-blinkable="true" data-gaze-range="2.4">' +
          '<circle class="face-ink" cx="17.8" cy="-2.2" r="3.9" fill="#231F1D"/>' +
          '<circle class="face-highlight" cx="16.4" cy="-3.4" r="1.25" fill="#FFFDF8"/>' +
          '</g>' +
          '<g class="face-sweat-group">' +
          '<path class="face-sweat" fill="#8AD4FA" stroke="#231F1D" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" d="M 27.6 -13.4 C 26.2 -10.6, 24.8 -8.6, 24.8 -6.8 C 24.8 -5.1, 26.0 -3.9, 27.6 -3.9 C 29.2 -3.9, 30.4 -5.1, 30.4 -6.8 C 30.4 -8.6, 29.0 -10.6, 27.6 -13.4 Z"/>' +
          '<circle class="face-highlight face-micro" cx="26.6" cy="-7.0" r="0.85" fill="#FFFDF8"/>' +
          '</g>' +
          '<g class="mouth-group" data-mouth-cy="4.4">' +
          '<path class="face-stroke" fill="none" stroke="#231F1D" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round" d="M -7.6 4.4 C -5.0 2.0, -2.6 2.0, 0 4.4 S 5.0 6.8, 7.6 4.4"/>' +
          '</g>',
        overlayMarkup:
          '<g class="uranus-stink-group">' +
          '<ellipse class="uranus-stink-mini" cx="153.5" cy="101.2" rx="3.8" ry="2.9" transform="rotate(-14, 153.5, 101.2)" fill="#B7D67C" stroke="#231F1D" stroke-width="2.1"/>' +
          '<path class="uranus-stink-cloud" fill="#B7D67C" stroke="none" d="M 159.0 100.8 C 159.6 94.0, 161.2 88.2, 165.4 88.8 C 165.8 81.2, 174.6 77.6, 179.6 83.6 C 185.8 83.4, 188.6 92.2, 184.0 97.4 C 185.6 103.6, 179.4 108.6, 173.4 106.0 C 168.4 109.2, 163.8 106.5, 159.0 100.8 Z"/>' +
          '<path class="uranus-stink-shade" fill="#98B85B" stroke="none" d="M 161.0 100.8 C 165.2 103.6, 170.2 103.6, 173.8 101.8 C 177.2 103.8, 181.6 102.6, 183.6 99.6 C 184.0 104.2, 178.6 107.8, 173.4 106.0 C 168.4 109.2, 163.8 106.5, 161.0 100.8 Z"/>' +
          '<path class="uranus-stink-curl" fill="none" stroke="#98B85B" stroke-width="2.6" stroke-linecap="round" d="M 164.0 98.2 C 166.8 92.4, 173.4 89.2, 177.8 91.6 C 181.2 93.4, 180.6 98.4, 176.8 98.8 C 174.0 99.0, 173.2 96.4, 175.0 95.0"/>' +
          '<path class="uranus-stink-outline" fill="none" stroke="#231F1D" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round" d="M 159.0 100.8 C 159.6 94.0, 161.2 88.2, 165.4 88.8 C 165.8 81.2, 174.6 77.6, 179.6 83.6 C 185.8 83.4, 188.6 92.2, 184.0 97.4 C 185.6 103.6, 179.4 108.6, 173.4 106.0 C 168.4 109.2, 163.8 106.5, 159.0 100.8 Z"/>' +
          '</g>' +
          '<g class="uranus-stink-wisps">' +
          '<path class="char-outer-stroke char-micro" fill="none" stroke="#231F1D" stroke-width="2.0" stroke-linecap="round" d="M 169.4 76.0 C 167.4 71.8, 171.8 68.4, 169.8 64.0"/>' +
          '<path class="char-outer-stroke char-micro" fill="none" stroke="#231F1D" stroke-width="2.0" stroke-linecap="round" d="M 178.2 75.8 C 176.6 71.8, 180.8 68.6, 179.0 64.4"/>' +
          '</g>',
        badgeMarkup: '',
      },
    },
  };
});

(function (root, factory) {
  'use strict';
  const pack = factory();
  if (typeof module === 'object' && module.exports) {
    module.exports = pack;
  }
  if (root) {
    root.SolarPlanetPacks = root.SolarPlanetPacks || {};
    root.SolarPlanetPacks[pack.planet] = pack;
  }
})(typeof globalThis !== 'undefined' ? globalThis : this, function () {
  'use strict';
  return {
    planet: 'neptune',
    primary: 'neptune/diamond-rain',
    alt: 'neptune/supersonic',
    expressions: {
      'neptune/diamond-rain': {
        id: 'neptune/diamond-rain',
        planet: 'neptune',
        label: 'Diamond Rain',
        labelVi: 'Đại Gia Mưa Kim Cương',
        astronomyNote: 'Áp suất cực đại sâu trong Hải Vương Tinh ép cacbon thành mưa kim cương rắn rơi lấp lánh',
        backMarkup: '',
        surfaceMarkup:
          '<path class="neptune-gem-sheen char-micro" fill="#99F6FF" fill-opacity="0.22" stroke="none" d="M 48.0 88.0 C 51.0 74.0, 60.0 60.0, 72.0 53.0 C 66.0 62.0, 58.0 74.0, 54.0 88.0 Z"/>',
        coreMarkup:
          '<ellipse class="face-blush face-micro" cx="-25.5" cy="4.4" rx="4.4" ry="2.4" fill="#FF9E94" fill-opacity="0.58" stroke="none"/>' +
          '<ellipse class="face-blush face-micro" cx="25.5" cy="4.4" rx="4.4" ry="2.4" fill="#FF9E94" fill-opacity="0.58" stroke="none"/>' +
          '<path class="face-detail-stroke" fill="none" stroke="#231F1D" stroke-width="2.1" stroke-linecap="round" d="M -23.8 -8.8 Q -17.6 -11.6, -11.8 -8.6"/>' +
          '<path class="face-detail-stroke" fill="none" stroke="#231F1D" stroke-width="2.1" stroke-linecap="round" d="M 11.6 -9.4 Q 17.8 -13.4, 24.0 -9.8"/>' +
          '<g class="eye-group eye-left" data-eye-cx="-17.7" data-eye-cy="-1.5" data-blinkable="false" data-gaze-range="0">' +
          '<path class="face-stroke" fill="none" stroke="#231F1D" stroke-width="2.8" stroke-linecap="round" stroke-linejoin="round" d="M -23.6 -3.2 C -21.4 2.8, -14.0 2.8, -11.8 -3.2"/>' +
          '<path class="face-detail-stroke" fill="none" stroke="#231F1D" stroke-width="2.0" stroke-linecap="round" d="M -23.2 -2.4 Q -26.0 -3.2, -27.8 -5.2"/>' +
          '<path class="face-detail-stroke face-micro" fill="none" stroke="#231F1D" stroke-width="1.8" stroke-linecap="round" d="M -22.2 -0.2 Q -24.8 -0.4, -26.6 -1.6"/>' +
          '</g>' +
          '<g class="eye-group eye-right" data-eye-cx="17.7" data-eye-cy="-1.5" data-blinkable="false" data-gaze-range="0">' +
          '<path class="face-stroke" fill="none" stroke="#231F1D" stroke-width="2.8" stroke-linecap="round" stroke-linejoin="round" d="M 11.8 -3.2 C 14.0 2.8, 21.4 2.8, 23.6 -3.2"/>' +
          '<path class="face-detail-stroke" fill="none" stroke="#231F1D" stroke-width="2.0" stroke-linecap="round" d="M 23.2 -2.4 Q 26.0 -3.2, 27.8 -5.2"/>' +
          '<path class="face-detail-stroke face-micro" fill="none" stroke="#231F1D" stroke-width="1.8" stroke-linecap="round" d="M 22.2 -0.2 Q 24.8 -0.4, 26.6 -1.6"/>' +
          '</g>' +
          '<g class="mouth-group" data-mouth-cy="4.5">' +
          '<path class="face-stroke" fill="none" stroke="#231F1D" stroke-width="2.7" stroke-linecap="round" stroke-linejoin="round" d="M -8.4 2.8 C -6.8 7.6, -1.4 7.6, 0 3.2 C 1.4 7.6, 7.0 7.6, 9.2 1.8"/>' +
          '<path class="face-detail-stroke face-micro" fill="none" stroke="#231F1D" stroke-width="1.7" stroke-linecap="round" d="M 8.6 0.6 Q 10.2 1.4, 10.6 3.0"/>' +
          '</g>',
        overlayMarkup:
          '<g class="neptune-diamond-a">' +
          '<path class="neptune-gem-base" fill="#99F6FF" stroke="none" d="M 58.31 97.67 L 65.59 96.38 L 69.29 100.69 L 64.28 110.29 L 56.29 102.98 Z"/>' +
          '<path class="neptune-gem-hi" fill="#E0FDFF" stroke="none" d="M 58.31 97.67 L 60.39 97.30 L 60.32 102.27 L 56.29 102.98 Z"/>' +
          '<path class="neptune-gem-table" fill="#E0FDFF" fill-opacity="0.72" stroke="none" d="M 60.39 97.30 L 63.51 96.75 L 65.26 101.40 L 60.32 102.27 Z"/>' +
          '<path class="neptune-gem-mid" fill="#67E8F9" stroke="none" d="M 63.51 96.75 L 65.59 96.38 L 69.29 100.69 L 65.26 101.40 Z"/>' +
          '<path class="neptune-gem-shade" fill="#22D3EE" stroke="none" d="M 65.26 101.40 L 69.29 100.69 L 64.28 110.29 Z"/>' +
          '<path class="neptune-gem-facet char-micro" fill="none" stroke="#0E7490" stroke-width="1.2" stroke-linecap="round" stroke-linejoin="round" d="M 56.29 102.98 L 69.29 100.69"/>' +
          '<path class="neptune-gem-facet char-micro" fill="none" stroke="#0E7490" stroke-width="1.2" stroke-linecap="round" stroke-linejoin="round" d="M 60.39 97.30 L 60.32 102.27 L 64.28 110.29"/>' +
          '<path class="neptune-gem-facet char-micro" fill="none" stroke="#0E7490" stroke-width="1.2" stroke-linecap="round" stroke-linejoin="round" d="M 63.51 96.75 L 65.26 101.40 L 64.28 110.29"/>' +
          '<path class="neptune-gem-outline" fill="none" stroke="#231F1D" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round" d="M 58.31 97.67 L 65.59 96.38 L 69.29 100.69 L 64.28 110.29 L 56.29 102.98 Z"/>' +
          '<path class="neptune-gem-base" fill="#99F6FF" stroke="none" d="M 27.44 66.58 L 36.42 64.67 L 41.21 69.86 L 35.41 82.00 L 25.17 73.27 Z"/>' +
          '<path class="neptune-gem-hi" fill="#E0FDFF" stroke="none" d="M 27.44 66.58 L 30.01 66.03 L 30.15 72.21 L 25.17 73.27 Z"/>' +
          '<path class="neptune-gem-table" fill="#E0FDFF" fill-opacity="0.72" stroke="none" d="M 30.01 66.03 L 33.86 65.21 L 36.24 70.91 L 30.15 72.21 Z"/>' +
          '<path class="neptune-gem-mid" fill="#67E8F9" stroke="none" d="M 33.86 65.21 L 36.42 64.67 L 41.21 69.86 L 36.24 70.91 Z"/>' +
          '<path class="neptune-gem-shade" fill="#22D3EE" stroke="none" d="M 36.24 70.91 L 41.21 69.86 L 35.41 82.00 Z"/>' +
          '<path class="neptune-gem-facet char-micro" fill="none" stroke="#0E7490" stroke-width="1.2" stroke-linecap="round" stroke-linejoin="round" d="M 25.17 73.27 L 41.21 69.86"/>' +
          '<path class="neptune-gem-facet char-micro" fill="none" stroke="#0E7490" stroke-width="1.2" stroke-linecap="round" stroke-linejoin="round" d="M 30.01 66.03 L 30.15 72.21 L 35.41 82.00"/>' +
          '<path class="neptune-gem-facet char-micro" fill="none" stroke="#0E7490" stroke-width="1.2" stroke-linecap="round" stroke-linejoin="round" d="M 33.86 65.21 L 36.24 70.91 L 35.41 82.00"/>' +
          '<path class="neptune-gem-outline" fill="none" stroke="#231F1D" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round" d="M 27.44 66.58 L 36.42 64.67 L 41.21 69.86 L 35.41 82.00 L 25.17 73.27 Z"/>' +
          '<path class="char-outer-stroke char-micro" fill="none" stroke="#231F1D" stroke-width="1.8" stroke-linecap="round" d="M 30.2 55.6 L 30.6 60.6"/>' +
          '<path class="char-outer-stroke char-micro" fill="none" stroke="#231F1D" stroke-width="1.8" stroke-linecap="round" d="M 35.8 57.0 L 36.2 60.4"/>' +
          '<circle class="neptune-gem-glint char-micro" cx="25.0" cy="63.0" r="1.4" fill="#E0FDFF" stroke="#231F1D" stroke-width="1.2"/>' +
          '</g>' +
          '<g class="neptune-diamond-b">' +
          '<path class="neptune-gem-base" fill="#99F6FF" stroke="none" d="M 165.51 86.94 L 173.98 89.06 L 175.91 95.52 L 165.87 103.54 L 160.77 91.75 Z"/>' +
          '<path class="neptune-gem-hi" fill="#E0FDFF" stroke="none" d="M 165.51 86.94 L 167.93 87.55 L 165.46 92.92 L 160.77 91.75 Z"/>' +
          '<path class="neptune-gem-table" fill="#E0FDFF" fill-opacity="0.72" stroke="none" d="M 167.93 87.55 L 171.56 88.45 L 171.22 94.35 L 165.46 92.92 Z"/>' +
          '<path class="neptune-gem-mid" fill="#67E8F9" stroke="none" d="M 171.56 88.45 L 173.98 89.06 L 175.91 95.52 L 171.22 94.35 Z"/>' +
          '<path class="neptune-gem-shade" fill="#22D3EE" stroke="none" d="M 171.22 94.35 L 175.91 95.52 L 165.87 103.54 Z"/>' +
          '<path class="neptune-gem-facet char-micro" fill="none" stroke="#0E7490" stroke-width="1.2" stroke-linecap="round" stroke-linejoin="round" d="M 160.77 91.75 L 175.91 95.52"/>' +
          '<path class="neptune-gem-facet char-micro" fill="none" stroke="#0E7490" stroke-width="1.2" stroke-linecap="round" stroke-linejoin="round" d="M 167.93 87.55 L 165.46 92.92 L 165.87 103.54"/>' +
          '<path class="neptune-gem-facet char-micro" fill="none" stroke="#0E7490" stroke-width="1.2" stroke-linecap="round" stroke-linejoin="round" d="M 171.56 88.45 L 171.22 94.35 L 165.87 103.54"/>' +
          '<path class="neptune-gem-outline" fill="none" stroke="#231F1D" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round" d="M 165.51 86.94 L 173.98 89.06 L 175.91 95.52 L 165.87 103.54 L 160.77 91.75 Z"/>' +
          '<path class="neptune-gem-base" fill="#99F6FF" stroke="none" d="M 152.06 137.29 L 160.29 135.09 L 164.98 139.70 L 160.23 151.31 L 150.30 143.64 Z"/>' +
          '<path class="neptune-gem-hi" fill="#E0FDFF" stroke="none" d="M 152.06 137.29 L 154.41 136.66 L 154.85 142.42 L 150.30 143.64 Z"/>' +
          '<path class="neptune-gem-table" fill="#E0FDFF" fill-opacity="0.72" stroke="none" d="M 154.41 136.66 L 157.94 135.72 L 160.43 140.92 L 154.85 142.42 Z"/>' +
          '<path class="neptune-gem-mid" fill="#67E8F9" stroke="none" d="M 157.94 135.72 L 160.29 135.09 L 164.98 139.70 L 160.43 140.92 Z"/>' +
          '<path class="neptune-gem-shade" fill="#22D3EE" stroke="none" d="M 160.43 140.92 L 164.98 139.70 L 160.23 151.31 Z"/>' +
          '<path class="neptune-gem-facet char-micro" fill="none" stroke="#0E7490" stroke-width="1.2" stroke-linecap="round" stroke-linejoin="round" d="M 150.30 143.64 L 164.98 139.70"/>' +
          '<path class="neptune-gem-facet char-micro" fill="none" stroke="#0E7490" stroke-width="1.2" stroke-linecap="round" stroke-linejoin="round" d="M 154.41 136.66 L 154.85 142.42 L 160.23 151.31"/>' +
          '<path class="neptune-gem-facet char-micro" fill="none" stroke="#0E7490" stroke-width="1.2" stroke-linecap="round" stroke-linejoin="round" d="M 157.94 135.72 L 160.43 140.92 L 160.23 151.31"/>' +
          '<path class="neptune-gem-outline" fill="none" stroke="#231F1D" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round" d="M 152.06 137.29 L 160.29 135.09 L 164.98 139.70 L 160.23 151.31 L 150.30 143.64 Z"/>' +
          '<path class="char-outer-stroke char-micro" fill="none" stroke="#231F1D" stroke-width="1.8" stroke-linecap="round" d="M 169.4 77.4 L 169.0 82.6"/>' +
          '<path class="char-outer-stroke char-micro" fill="none" stroke="#231F1D" stroke-width="1.8" stroke-linecap="round" d="M 174.6 79.4 L 174.2 83.2"/>' +
          '<path class="char-outer-stroke char-micro" fill="none" stroke="#231F1D" stroke-width="1.8" stroke-linecap="round" d="M 155.4 126.8 L 155.8 131.6"/>' +
          '<circle class="neptune-gem-glint char-micro" cx="178.4" cy="86.8" r="1.35" fill="#E0FDFF" stroke="#231F1D" stroke-width="1.2"/>' +
          '<circle class="neptune-gem-glint char-micro" cx="167.2" cy="148.6" r="1.4" fill="#E0FDFF" stroke="#231F1D" stroke-width="1.2"/>' +
          '</g>',
        badgeMarkup: '',
      },
      'neptune/supersonic': {
        id: 'neptune/supersonic',
        planet: 'neptune',
        label: '2,400 km/h Supersonic Wind',
        labelVi: 'Gió Siêu Thanh 2.400 km/h',
        astronomyNote: 'Hải Vương Tinh sở hữu những cơn gió mạnh nhất hệ Mặt Trời đạt tốc độ siêu thanh hơn 2.400 km/h',
        backMarkup:
          '<g class="neptune-wind-back-group">' +
          '<path class="neptune-wind-back" fill="#BAE6FD" fill-opacity="0.72" stroke="none" d="M 142.0 62.0 C 158.0 60.0, 174.0 58.8, 185.0 61.2 C 176.0 65.2, 160.0 66.8, 144.0 68.0 Z"/>' +
          '<path class="neptune-wind-back" fill="#99F6FF" fill-opacity="0.62" stroke="none" d="M 148.0 82.0 C 164.0 80.4, 178.0 80.2, 187.0 83.4 C 177.0 86.8, 163.0 87.6, 150.0 88.4 Z"/>' +
          '<path class="neptune-wind-back" fill="#BAE6FD" fill-opacity="0.68" stroke="none" d="M 136.0 132.0 C 154.0 130.0, 172.0 128.0, 184.0 131.6 C 174.0 135.8, 156.0 137.4, 134.0 138.4 Z"/>' +
          '<path class="char-outer-stroke" fill="none" stroke="#231F1D" stroke-width="2.1" stroke-linecap="round" d="M 14.0 74.0 C 26.0 72.2, 38.0 71.8, 49.0 72.8"/>' +
          '<path class="char-outer-stroke" fill="none" stroke="#231F1D" stroke-width="2.1" stroke-linecap="round" d="M 18.0 91.5 C 28.0 90.2, 37.0 90.0, 45.0 90.8"/>' +
          '<path class="char-outer-stroke" fill="none" stroke="#231F1D" stroke-width="2.2" stroke-linecap="round" d="M 152.0 60.2 C 165.0 58.8, 176.0 58.8, 186.0 61.0"/>' +
          '<path class="char-outer-stroke" fill="none" stroke="#231F1D" stroke-width="2.1" stroke-linecap="round" d="M 156.0 81.2 C 168.0 80.0, 178.0 80.4, 187.0 83.2"/>' +
          '</g>',
        surfaceMarkup:
          '<path class="neptune-wind-sheen char-micro" fill="#99F6FF" fill-opacity="0.22" stroke="none" d="M 44.0 74.0 C 68.0 72.0, 94.0 73.0, 124.0 71.0 L 130.0 74.8 C 96.0 76.8, 68.0 75.8, 44.0 77.8 Z"/>',
        coreMarkup:
          '<ellipse class="face-blush face-micro" cx="-21.5" cy="4.4" rx="4.0" ry="2.2" fill="#FF9E94" fill-opacity="0.54" stroke="none"/>' +
          '<ellipse class="face-blush face-micro" cx="27.5" cy="4.2" rx="4.2" ry="2.4" fill="#FF9E94" fill-opacity="0.58" stroke="none"/>' +
          '<path class="face-detail-stroke" fill="none" stroke="#231F1D" stroke-width="2.1" stroke-linecap="round" d="M -21.0 -9.6 Q -15.5 -9.0, -10.5 -6.2"/>' +
          '<path class="face-detail-stroke" fill="none" stroke="#231F1D" stroke-width="2.1" stroke-linecap="round" d="M 26.2 -9.4 Q 20.8 -8.8, 15.8 -6.0"/>' +
          '<g class="eye-group eye-left" data-eye-cx="-15.2" data-eye-cy="-1.4" data-blinkable="false" data-gaze-range="0">' +
          '<path class="face-stroke" fill="none" stroke="#231F1D" stroke-width="2.9" stroke-linecap="round" stroke-linejoin="round" d="M -20.5 -6.0 L -10.0 -1.4 L -20.5 3.2"/>' +
          '<path class="face-detail-stroke face-micro" fill="none" stroke="#231F1D" stroke-width="1.6" stroke-linecap="round" d="M -21.8 5.2 Q -17.0 6.6, -12.8 4.8"/>' +
          '</g>' +
          '<g class="eye-group eye-right" data-eye-cx="21.0" data-eye-cy="-1.4" data-blinkable="false" data-gaze-range="0">' +
          '<path class="face-stroke" fill="none" stroke="#231F1D" stroke-width="2.9" stroke-linecap="round" stroke-linejoin="round" d="M 26.0 -5.8 L 16.0 -1.4 L 26.0 3.0"/>' +
          '<path class="face-detail-stroke face-micro" fill="none" stroke="#231F1D" stroke-width="1.6" stroke-linecap="round" d="M 18.0 5.0 Q 22.0 6.4, 26.4 5.0"/>' +
          '</g>' +
          '<g class="mouth-group" data-mouth-cy="5.8">' +
          '<path class="face-mouth-interior" fill="#3A1F1D" stroke="none" d="M -0.5 3.6 C 2.0 1.4, 8.8 1.2, 11.4 3.4 C 13.6 5.2, 12.6 8.8, 9.2 9.6 C 5.8 10.4, 0.2 9.4, -1.2 7.2 C -2.0 5.8, -1.6 4.5, -0.5 3.6 Z"/>' +
          '<path class="face-tongue" fill="#F27B72" stroke="none" d="M 3.2 8.2 C 5.4 6.2, 9.4 6.2, 10.8 8.0 C 9.0 9.6, 5.2 9.8, 3.2 8.2 Z"/>' +
          '<path class="face-stroke" fill="none" stroke="#231F1D" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round" d="M -0.5 3.6 C 2.0 1.4, 8.8 1.2, 11.4 3.4 C 13.6 5.2, 12.6 8.8, 9.2 9.6 C 5.8 10.4, 0.2 9.4, -1.2 7.2 C -2.0 5.8, -1.6 4.5, -0.5 3.6 Z"/>' +
          '<path class="face-detail-stroke face-micro" fill="none" stroke="#231F1D" stroke-width="1.7" stroke-linecap="round" d="M 14.0 4.6 Q 16.0 5.4, 15.2 7.2"/>' +
          '</g>',
        overlayMarkup:
          '<g class="neptune-wind-front-group">' +
          '<path class="neptune-wind-ribbon-top" fill="#E0FDFF" fill-opacity="0.72" stroke="none" d="M 15.0 58.6 C 52.0 52.0, 106.0 52.0, 148.0 57.6 C 162.0 59.4, 174.0 61.6, 185.0 64.8 C 172.0 65.2, 157.0 64.0, 143.0 62.2 C 103.0 57.0, 52.0 56.8, 15.0 58.6 Z"/>' +
          '<path class="neptune-wind-ribbon-core char-micro" fill="#67E8F9" fill-opacity="0.58" stroke="none" d="M 32.0 56.8 C 68.0 53.6, 112.0 53.8, 152.0 59.0 C 164.0 60.6, 173.0 62.4, 181.0 64.2 C 169.0 63.8, 157.0 62.4, 145.0 60.8 C 107.0 56.0, 66.0 56.0, 32.0 56.8 Z"/>' +
          '<path class="char-outer-stroke" fill="none" stroke="#231F1D" stroke-width="2.1" stroke-linecap="round" d="M 16.0 55.6 C 34.0 52.8, 52.0 51.8, 68.0 52.2"/>' +
          '<path class="char-outer-stroke" fill="none" stroke="#231F1D" stroke-width="2.1" stroke-linecap="round" d="M 142.0 57.2 C 158.0 58.8, 173.0 61.0, 185.0 64.8 C 188.0 65.8, 187.4 69.2, 183.0 69.4"/>' +
          '<path class="char-outer-stroke char-micro" fill="none" stroke="#231F1D" stroke-width="1.8" stroke-linecap="round" d="M 22.0 48.2 C 34.0 46.2, 46.0 46.4, 54.0 49.0 C 57.5 50.2, 56.8 53.6, 53.0 53.6"/>' +
          '<path class="neptune-wind-ribbon-bot" fill="#99F6FF" fill-opacity="0.64" stroke="none" d="M 18.0 133.8 C 56.0 137.0, 108.0 136.4, 154.0 131.6 C 168.0 130.2, 179.0 128.0, 186.0 124.2 C 180.0 131.2, 168.0 135.4, 152.0 137.4 C 106.0 142.8, 54.0 141.4, 18.0 133.8 Z"/>' +
          '<path class="neptune-wind-ribbon-bot-core char-micro" fill="#E0FDFF" fill-opacity="0.72" stroke="none" d="M 38.0 135.8 C 74.0 138.6, 114.0 138.4, 154.0 134.0 C 166.0 132.6, 175.0 130.2, 182.0 127.0 C 174.0 132.2, 163.0 135.0, 150.0 136.6 C 112.0 141.0, 72.0 140.4, 38.0 135.8 Z"/>' +
          '<path class="char-outer-stroke" fill="none" stroke="#231F1D" stroke-width="2.1" stroke-linecap="round" d="M 19.0 134.6 C 32.0 136.8, 46.0 138.4, 60.0 139.2"/>' +
          '<path class="char-outer-stroke" fill="none" stroke="#231F1D" stroke-width="2.1" stroke-linecap="round" d="M 140.0 138.2 C 157.0 136.8, 174.0 132.8, 184.0 126.2 C 187.4 123.8, 185.6 119.6, 181.4 121.2"/>' +
          '<path class="char-outer-stroke char-micro" fill="none" stroke="#231F1D" stroke-width="1.9" stroke-linecap="round" d="M 164.0 95.8 C 173.0 95.6, 180.5 93.4, 184.2 89.2 C 186.6 86.4, 184.0 83.0, 180.8 84.8"/>' +
          '<path class="char-outer-stroke char-micro" fill="none" stroke="#231F1D" stroke-width="1.8" stroke-linecap="round" d="M 152.0 145.4 C 163.0 144.4, 172.0 141.8, 177.5 137.4"/>' +
          '<path class="char-outer-stroke char-micro" fill="none" stroke="#231F1D" stroke-width="1.8" stroke-linecap="round" d="M 19.0 82.6 L 36.0 81.8"/>' +
          '<path class="char-outer-stroke char-micro" fill="none" stroke="#231F1D" stroke-width="1.8" stroke-linecap="round" d="M 22.0 124.8 L 38.0 125.6"/>' +
          '</g>',
        orbits: [
          {
            id: 'ice-jet-north',
            cx: 100,
            cy: 88,
            radius: 74,
            inclinationDeg: 77,
            tiltDeg: -8,
            speed: 2.35,
            phaseDeg: 16,
            depthScale: 0.2,
            markup:
              '<circle class="neptune-ice-grain" cx="0" cy="0" r="2.1" fill="#E0FDFF" stroke="#0E7490" stroke-width="1.3"/>',
          },
          {
            id: 'ice-jet-south',
            cx: 100,
            cy: 116,
            radius: 84,
            inclinationDeg: 74,
            tiltDeg: 9,
            speed: 1.68,
            phaseDeg: 194,
            depthScale: 0.18,
            markup:
              '<circle class="neptune-ice-grain" cx="0" cy="0" r="2.1" fill="#E0FDFF" stroke="#0E7490" stroke-width="1.3"/>',
          },
        ],
        badgeMarkup: '',
      },
    },
  };
});

(function (root, factory) {
  'use strict';
  const pack = factory();
  if (typeof module === 'object' && module.exports) {
    module.exports = pack;
  }
  if (root) {
    root.SolarPlanetPacks = root.SolarPlanetPacks || {};
    root.SolarPlanetPacks[pack.planet] = pack;
  }
})(typeof globalThis !== 'undefined' ? globalThis : this, function () {
  'use strict';
  return {
    planet: 'pluto',
    primary: 'pluto/heart-glow',
    alt: 'pluto/pout-heart',
    expressions: {
      'pluto/heart-glow': {
        id: 'pluto/heart-glow',
        planet: 'pluto',
        label: 'Sputnik Heart Glow',
        labelVi: 'Trái Tim Băng Nitơ',
        astronomyNote: 'Dù là hành tinh lùn xa xôi, Sao Diêm Vương vẫn luôn vui tươi tỏa sáng với sông băng nitơ hình trái tim Sputnik Planitia',
        backMarkup: '',
        surfaceMarkup:
          '<g class="pluto-heart-pulse">' +
          '<path class="pluto-heart-glow" fill="#F7B6C8" fill-opacity="0.32" stroke="none" d="M 122 106.5 C 114 99.5, 99 102.5, 99 113.5 C 99 123, 111.5 133, 122 133 C 132.5 133, 145 123, 145 113.5 C 145 102.5, 130 99.5, 122 106.5 Z"/>' +
          '<path class="pluto-heart-blush" fill="#F7B6C8" fill-opacity="0.58" stroke="none" d="M 122 109 C 115 103, 102 105, 102 114 C 102 122, 113 130, 122 130 C 131 130, 142 122, 142 114 C 142 105, 129 103, 122 109 Z"/>' +
          '<ellipse class="pluto-heart-glint char-micro" cx="113.0" cy="111.5" rx="4.4" ry="2.5" transform="rotate(-22 113.0 111.5)" fill="#FFEAF0" fill-opacity="0.62" stroke="none"/>' +
          '</g>',
        coreMarkup:
          '<ellipse class="face-blush face-micro" cx="-25.5" cy="4.4" rx="4.6" ry="2.6" fill="#F28B7D" fill-opacity="0.56" stroke="none"/>' +
          '<ellipse class="face-blush face-micro" cx="25.5" cy="4.4" rx="4.6" ry="2.6" fill="#F28B7D" fill-opacity="0.56" stroke="none"/>' +
          '<path class="face-detail-stroke face-micro" fill="none" stroke="#231F1D" stroke-width="1.9" stroke-linecap="round" d="M -22.4 -11.0 Q -18.0 -13.4, -13.6 -10.8"/>' +
          '<path class="face-detail-stroke face-micro" fill="none" stroke="#231F1D" stroke-width="1.9" stroke-linecap="round" d="M 13.6 -10.8 Q 18.0 -13.4, 22.4 -11.0"/>' +
          '<g class="eye-group eye-left" data-eye-cx="-18.0" data-eye-cy="-2.2" data-blinkable="true" data-gaze-range="2.8">' +
          '<ellipse class="face-ink" cx="-18.0" cy="-2.2" rx="4.7" ry="5.8" fill="#231F1D" stroke="none"/>' +
          '<circle class="face-highlight" cx="-19.5" cy="-4.5" r="1.95" fill="#FFFDF8" stroke="none"/>' +
          '<circle class="face-highlight face-micro" cx="-16.0" cy="0.5" r="0.95" fill="#FFFDF8" stroke="none"/>' +
          '</g>' +
          '<g class="eye-group eye-right" data-eye-cx="18.0" data-eye-cy="-2.2" data-blinkable="true" data-gaze-range="2.8">' +
          '<ellipse class="face-ink" cx="18.0" cy="-2.2" rx="4.7" ry="5.8" fill="#231F1D" stroke="none"/>' +
          '<circle class="face-highlight" cx="16.5" cy="-4.5" r="1.95" fill="#FFFDF8" stroke="none"/>' +
          '<circle class="face-highlight face-micro" cx="20.0" cy="0.5" r="0.95" fill="#FFFDF8" stroke="none"/>' +
          '</g>' +
          '<g class="mouth-group" data-mouth-cy="4.0">' +
          '<path class="face-stroke" fill="none" stroke="#231F1D" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round" d="M -8.0 1.5 C -6.8 6.8, -1.4 6.8, 0 2.0 C 1.4 6.8, 6.8 6.8, 8.0 1.5"/>' +
          '</g>',
        overlayMarkup: '',
        badgeMarkup: '',
      },
      'pluto/pout-heart': {
        id: 'pluto/pout-heart',
        planet: 'pluto',
        label: 'Pouting Dwarf Planet',
        labelVi: 'Dỗi Hành Tinh Lùn',
        astronomyNote: 'Sông băng nitơ hình trái tim (Sputnik Planitia) luôn co giãn nhẹ theo chu kỳ lạnh sâu −230°C ở rìa vành đai Kuiper',
        backMarkup: '',
        surfaceMarkup:
          '<g class="pluto-frost-group">' +
          '<path class="pluto-frost-cap" fill="#CFFAFE" fill-opacity="0.28" stroke="none" d="M 36 42 L 164 42 L 164 68 C 142 56, 118 56, 100 56 C 82 56, 58 56, 36 68 Z"/>' +
          '<path class="pluto-frost-shimmer char-micro" fill="#E0F2FE" fill-opacity="0.52" stroke="none" d="M 53.0 74.0 C 55.6 66.8, 60.4 61.2, 66.2 57.6 C 61.8 63.0, 57.6 68.4, 53.0 74.0 Z"/>' +
          '<path class="pluto-frost-shimmer char-micro" fill="#E0F2FE" fill-opacity="0.52" stroke="none" d="M 147.0 74.0 C 144.4 66.8, 139.6 61.2, 133.8 57.6 C 138.2 63.0, 142.4 68.4, 147.0 74.0 Z"/>' +
          '</g>' +
          '<g class="pluto-heart-pulse">' +
          '<path class="pluto-heart-glow" fill="#F497B6" fill-opacity="0.34" stroke="none" d="M 122 106.5 C 114 99.5, 99 102.5, 99 113.5 C 99 123, 111.5 133, 122 133 C 132.5 133, 145 123, 145 113.5 C 145 102.5, 130 99.5, 122 106.5 Z"/>' +
          '<path class="pluto-heart-vivid" fill="#F497B6" fill-opacity="0.72" stroke="none" d="M 122 109 C 115 103, 102 105, 102 114 C 102 122, 113 130, 122 130 C 131 130, 142 122, 142 114 C 142 105, 129 103, 122 109 Z"/>' +
          '<path class="pluto-heart-core" fill="#F7B6CC" fill-opacity="0.46" stroke="none" d="M 122 111.5 C 117 107, 106.5 108.5, 106.5 114.8 C 106.5 120.5, 115 126.5, 122 126.5 C 129 126.5, 137.5 120.5, 137.5 114.8 C 137.5 108.5, 127 107, 122 111.5 Z"/>' +
          '<ellipse class="pluto-heart-glint char-micro" cx="113.0" cy="111.8" rx="4.2" ry="2.4" transform="rotate(-22 113.0 111.8)" fill="#FFEAF2" fill-opacity="0.68" stroke="none"/>' +
          '</g>',
        coreMarkup:
          '<ellipse class="face-blush face-micro" cx="-24.4" cy="4.8" rx="4.8" ry="2.8" fill="#F28B7D" fill-opacity="0.62" stroke="none"/>' +
          '<ellipse class="face-blush face-micro" cx="24.4" cy="4.8" rx="4.8" ry="2.8" fill="#F28B7D" fill-opacity="0.62" stroke="none"/>' +
          '<path class="face-detail-stroke" fill="none" stroke="#231F1D" stroke-width="2.0" stroke-linecap="round" d="M -23.0 -12.8 Q -18.0 -12.6, -13.6 -10.8"/>' +
          '<path class="face-detail-stroke" fill="none" stroke="#231F1D" stroke-width="2.0" stroke-linecap="round" d="M 23.0 -12.8 Q 18.0 -12.6, 13.6 -10.8"/>' +
          '<g class="eye-group eye-left" data-eye-cx="-18.0" data-eye-cy="-2.8" data-blinkable="true" data-gaze-range="2.4">' +
          '<ellipse class="face-ink" cx="-18.0" cy="-2.8" rx="5.0" ry="5.8" fill="#231F1D" stroke="none"/>' +
          '<circle class="face-highlight" cx="-19.4" cy="-5.2" r="2.05" fill="#FFFDF8" stroke="none"/>' +
          '<circle class="face-highlight face-micro" cx="-16.0" cy="-0.2" r="1.05" fill="#FFFDF8" stroke="none"/>' +
          '</g>' +
          '<g class="eye-group eye-right" data-eye-cx="18.0" data-eye-cy="-2.8" data-blinkable="true" data-gaze-range="2.4">' +
          '<ellipse class="face-ink" cx="18.0" cy="-2.8" rx="5.0" ry="5.8" fill="#231F1D" stroke="none"/>' +
          '<circle class="face-highlight" cx="16.6" cy="-5.2" r="2.05" fill="#FFFDF8" stroke="none"/>' +
          '<circle class="face-highlight face-micro" cx="20.0" cy="-0.2" r="1.05" fill="#FFFDF8" stroke="none"/>' +
          '</g>' +
          '<path class="face-detail-stroke face-micro" fill="none" stroke="#231F1D" stroke-width="1.9" stroke-linecap="round" d="M -25.8 3.6 C -28.8 5.2, -28.4 8.4, -24.2 9.2"/>' +
          '<path class="face-detail-stroke face-micro" fill="none" stroke="#231F1D" stroke-width="1.9" stroke-linecap="round" d="M 25.8 3.6 C 28.8 5.2, 28.4 8.4, 24.2 9.2"/>' +
          '<g class="mouth-group" data-mouth-cy="5.2">' +
          '<path class="face-stroke" fill="none" stroke="#231F1D" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round" d="M -5.0 5.6 C -3.8 2.4, -1.0 2.4, 0 4.8 C 1.0 2.4, 3.8 2.4, 5.0 5.6"/>' +
          '<path class="face-detail-stroke face-micro" fill="none" stroke="#231F1D" stroke-width="1.5" stroke-linecap="round" d="M -1.6 9.4 Q 0 10.2, 1.6 9.4"/>' +
          '</g>',
        overlayMarkup:
          '<g class="pluto-puff-group">' +
          '<path class="pluto-icy-puff char-micro" fill="#BAE6FD" fill-opacity="0.86" stroke="none" d="M 42.0 91.8 C 38.0 87.5, 31.0 85.2, 27.8 87.6 C 25.0 89.8, 26.8 94.2, 31.2 94.6 C 34.8 95.0, 38.6 93.8, 42.0 91.8 Z"/>' +
          '<circle class="pluto-icy-puff char-micro" cx="24.6" cy="83.8" r="1.5" fill="#BAE6FD" fill-opacity="0.88" stroke="none"/>' +
          '<circle class="pluto-icy-puff char-micro" cx="21.6" cy="88.0" r="1.05" fill="#BAE6FD" fill-opacity="0.82" stroke="none"/>' +
          '<path class="pluto-puff-rim char-micro" fill="none" stroke="#38BDF8" stroke-opacity="0.90" stroke-width="1.8" stroke-linecap="round" d="M 41.2 91.6 C 37.2 87.6, 31.0 85.8, 27.6 88.0 C 25.4 89.4, 25.8 92.8, 28.6 93.6"/>' +
          '<path class="pluto-puff-rim char-micro" fill="none" stroke="#38BDF8" stroke-opacity="0.82" stroke-width="1.6" stroke-linecap="round" d="M 38.2 95.6 C 34.4 97.4, 30.2 97.2, 27.8 95.4"/>' +
          '</g>',
        badgeMarkup: '',
      },
    },
  };
});

(function (root, factory) {
  'use strict';
  const isNode = typeof module === 'object' && module.exports;
  const PLANET_ORDER = [
    'sun',
    'mercury',
    'venus',
    'earth',
    'mars',
    'jupiter',
    'saturn',
    'uranus',
    'neptune',
    'pluto',
  ];
  const packs = {};
  if (isNode) {
    PLANET_ORDER.forEach(function (planet) {
      packs[planet] = require('./planets/' + planet + '.js');
    });
  } else if (root && root.SolarPlanetPacks) {
    PLANET_ORDER.forEach(function (planet) {
      if (root.SolarPlanetPacks[planet]) {
        packs[planet] = root.SolarPlanetPacks[planet];
      }
    });
  }
  const api = factory(PLANET_ORDER, packs);
  if (isNode) {
    module.exports = api;
  }
  if (root) {
    root.SolarCharacterExpressions = api;
  }
})(typeof globalThis !== 'undefined' ? globalThis : this, function (PLANET_ORDER, packs) {
  'use strict';

  const SIGNATURE_BY_ID = {};
  const PRIMARY_SIGNATURE_BY_PLANET = {};
  const ALL_SIGNATURE_IDS = [];

  PLANET_ORDER.forEach(function (planet) {
    const pack = packs[planet];
    if (!pack || !pack.expressions) {
      return;
    }
    PRIMARY_SIGNATURE_BY_PLANET[planet] = pack.primary;
    const keys = Object.keys(pack.expressions);
    const ordered = pack.primary ? [pack.primary].concat(keys.filter(function (k) { return k !== pack.primary; })) : keys;
    ordered.forEach(function (exprId) {
      SIGNATURE_BY_ID[exprId] = pack.expressions[exprId];
      ALL_SIGNATURE_IDS.push(exprId);
    });
  });

  return {
    PLANET_ORDER: PLANET_ORDER,
    CHARACTER_EXPRESSIONS: packs,
    SIGNATURE_BY_ID: SIGNATURE_BY_ID,
    PRIMARY_SIGNATURE_BY_PLANET: PRIMARY_SIGNATURE_BY_PLANET,
    ALL_SIGNATURE_IDS: ALL_SIGNATURE_IDS,
  };
});

(function (root, factory) {
  'use strict';
  const isNode = typeof module === 'object' && module.exports;
  const shared = isNode ? require('./shared.js') : root.SolarSharedExpressions;
  const orbits = isNode ? require('./orbits.js') : root.SolarOrbitSystem;
  const api = factory(shared, orbits, root, isNode);
  if (isNode) {
    module.exports = api;
  }
  if (root) {
    root.SolarAvatarComposer = api;
  }
})(typeof globalThis !== 'undefined' ? globalThis : this, function (shared, orbits, root, isNode) {
  'use strict';

  const SVG_NS = 'http://www.w3.org/2000/svg';

  const PLANET_FACE_CONFIG = {
    sun: { scale: 0.86, badgeAnchor: [156, 26, 0.88] },
    mercury: { scale: 1.0, badgeAnchor: [144, 34, 0.96] },
    venus: { scale: 1.0, badgeAnchor: [152, 28, 0.9] },
    earth: { scale: 0.96, badgeAnchor: [154, 42, 1.0] },
    mars: { scale: 1.0, badgeAnchor: [144, 34, 0.96] },
    jupiter: { scale: 1.0, badgeAnchor: [143, 34, 0.96] },
    saturn: { scale: 1.0, badgeAnchor: [148, 34, 0.96] },
    uranus: { scale: 0.8, badgeAnchor: [36, 46, 0.96] },
    neptune: { scale: 1.0, badgeAnchor: [143, 34, 0.96] },
    pluto: { scale: 1.0, badgeAnchor: [154, 40, 1.0] },
  };

  function getPackMap(extraPacks) {
    const packs = {};
    if (root && root.SolarPlanetPacks) {
      Object.assign(packs, root.SolarPlanetPacks);
    }
    if (root && root.SolarCharacterExpressions && root.SolarCharacterExpressions.CHARACTER_EXPRESSIONS) {
      Object.assign(packs, root.SolarCharacterExpressions.CHARACTER_EXPRESSIONS);
    }
    if (isNode) {
      const fs = require('fs');
      const path = require('path');
      const charsPath = path.join(__dirname, 'characters.js');
      if (fs.existsSync(charsPath)) {
        const charReg = require(charsPath);
        if (charReg && charReg.CHARACTER_EXPRESSIONS) {
          Object.assign(packs, charReg.CHARACTER_EXPRESSIONS);
        }
      }
    }
    if (extraPacks) {
      Object.assign(packs, extraPacks);
    }
    return packs;
  }

  function resolveExpressionId(nameOrState, planetId, extraPacks) {
    if (nameOrState === '' || nameOrState === null || nameOrState === undefined || nameOrState === 'none') {
      return 'none';
    }
    const key = String(nameOrState);
    if (Object.prototype.hasOwnProperty.call(shared.SHARED_EXPRESSIONS, key)) {
      return key;
    }
    if (Object.prototype.hasOwnProperty.call(shared.THYCA_STATE_MAP, key)) {
      return shared.THYCA_STATE_MAP[key];
    }
    const packs = getPackMap(extraPacks);
    if (key.includes('/')) {
      const owner = key.split('/')[0];
      if (planetId && owner !== planetId) {
        throw new Error('Expression ' + key + ' belongs to planet ' + owner + ', not ' + planetId);
      }
      const pack = packs[owner];
      if (pack && pack.expressions && Object.prototype.hasOwnProperty.call(pack.expressions, key)) {
        return key;
      }
    }
    if (planetId && packs[planetId] && packs[planetId].expressions) {
      const localId = planetId + '/' + key;
      if (Object.prototype.hasOwnProperty.call(packs[planetId].expressions, localId)) {
        return localId;
      }
      if (key === 'primary' && packs[planetId].primary) {
        return packs[planetId].primary;
      }
      if (key === 'alt') {
        if (packs[planetId].alt) {
          return packs[planetId].alt;
        }
        const altKey = Object.keys(packs[planetId].expressions).find(function (k) {
          return k !== packs[planetId].primary;
        });
        if (altKey) {
          return altKey;
        }
      }
    }
    throw new Error('Unknown expression or Thyca state: ' + key);
  }

  function getExpressionDef(planetId, expressionId, extraPacks) {
    if (!Object.prototype.hasOwnProperty.call(PLANET_FACE_CONFIG, planetId)) {
      throw new Error('Unknown planet ID: ' + String(planetId));
    }
    const resolvedId = resolveExpressionId(expressionId, planetId, extraPacks);
    if (resolvedId === 'none') {
      return { resolvedId: 'none', expr: null };
    }
    if (Object.prototype.hasOwnProperty.call(shared.SHARED_EXPRESSIONS, resolvedId)) {
      return { resolvedId: resolvedId, expr: shared.SHARED_EXPRESSIONS[resolvedId] };
    }
    const packs = getPackMap(extraPacks);
    const expr = packs[planetId].expressions[resolvedId];
    return { resolvedId: resolvedId, expr: expr };
  }

  function composeExpressionLayers(planetId, expressionId, slotMeta, extraPacks) {
    const def = getExpressionDef(planetId, expressionId, extraPacks);
    if (def.resolvedId === 'none') {
      return { resolvedId: 'none', backXml: '', surfaceXml: '', faceXml: '' };
    }
    const expr = def.expr;
    const cfg = PLANET_FACE_CONFIG[planetId];
    const centerParts = String((slotMeta && slotMeta.center) || '100,90')
      .split(',')
      .map(Number);
    const cx = centerParts[0];
    const cy = centerParts[1];
    const rot = Number((slotMeta && slotMeta.orientation) || 0);
    const parts = ['translate(' + cx + ', ' + cy + ')'];
    if (rot) {
      parts.push('rotate(' + rot + ')');
    }
    if (cfg.scale !== 1) {
      parts.push('scale(' + cfg.scale + ')');
    }

    const compiledOrbits =
      orbits && Array.isArray(expr.orbits) && expr.orbits.length > 0
        ? orbits.compileOrbitActors(expr.orbits, planetId)
        : { backXml: '', frontXml: '', count: 0 };

    const rawBack = (expr.backMarkup || '') + compiledOrbits.backXml;
    const backXml = rawBack
      ? '<g class="expr-back" data-expression="' + def.resolvedId + '">' + rawBack + '</g>'
      : '';
    const surfaceXml = expr.surfaceMarkup
      ? '<g class="expr-surface" data-expression="' + def.resolvedId + '">' + expr.surfaceMarkup + '</g>'
      : '';

    let faceXml =
      '<g class="face-core" data-expression="' +
      def.resolvedId +
      '" transform="' +
      parts.join(' ') +
      '">' +
      expr.coreMarkup +
      '</g>';

    const rawOverlay = (expr.overlayMarkup || '') + compiledOrbits.frontXml;
    if (rawOverlay || compiledOrbits.count > 0) {
      faceXml += '<g class="expr-overlay" data-expression="' + def.resolvedId + '">' + rawOverlay + '</g>';
    }

    if (expr.badgeMarkup) {
      const bx = cfg.badgeAnchor[0];
      const by = cfg.badgeAnchor[1];
      const bs = cfg.badgeAnchor[2];
      const badgeParts = ['translate(' + bx + ', ' + by + ')'];
      if (bs !== 1) {
        badgeParts.push('scale(' + bs + ')');
      }
      faceXml +=
        '<g class="face-badge" data-expression="' +
        def.resolvedId +
        '" transform="' +
        badgeParts.join(' ') +
        '">' +
        expr.badgeMarkup +
        '</g>';
    }

    return {
      resolvedId: def.resolvedId,
      backXml: backXml,
      surfaceXml: surfaceXml,
      faceXml: faceXml,
    };
  }

  function composeFaceMarkup(planetId, expressionId, slotMeta, extraPacks) {
    return composeExpressionLayers(planetId, expressionId, slotMeta, extraPacks).faceXml;
  }

  function replaceOrAppendSvgMarkup(doc, parentEl, xmlMarkup, replace) {
    if (!parentEl) return;
    if (replace) {
      parentEl.textContent = '';
    }
    if (!xmlMarkup) return;
    if (typeof DOMParser !== 'undefined') {
      const parsed = new DOMParser().parseFromString(
        '<svg xmlns="' + SVG_NS + '">' + xmlMarkup + '</svg>',
        'image/svg+xml'
      );
      if (parsed.getElementsByTagName('parsererror').length > 0) {
        throw new Error('Failed to parse SVG markup fragment');
      }
      Array.prototype.slice.call(parsed.documentElement.childNodes).forEach(function (child) {
        parentEl.appendChild(doc.importNode(child, true));
      });
      return;
    }
    const holder = doc.createElementNS(SVG_NS, 'g');
    holder.innerHTML = xmlMarkup;
    while (holder.firstChild) {
      parentEl.appendChild(holder.firstChild);
    }
  }

  function collectAllElements(rootEl) {
    if (!rootEl) return [];
    if (typeof rootEl.querySelectorAll === 'function') {
      const list = Array.prototype.slice.call(rootEl.querySelectorAll('*'));
      if (list.length > 0) return list;
    }
    const out = [];
    function walk(node) {
      if (!node) return;
      const kids = node.children || node.childNodes;
      if (!kids) return;
      for (let i = 0; i < kids.length; i += 1) {
        const child = kids[i];
        if (child && typeof child.getAttribute === 'function') {
          out.push(child);
          walk(child);
        }
      }
    }
    walk(rootEl);
    return out;
  }

  function scopeSvgIds(svgEl, uid) {
    if (!svgEl || uid === undefined || uid === null) return {};
    const suffix = '-u' + String(uid);
    const idMap = {};
    const defTags = ['clipPath', 'radialGradient', 'linearGradient'];
    for (let t = 0; t < defTags.length; t += 1) {
      const nodes =
        typeof svgEl.querySelectorAll === 'function'
          ? Array.prototype.slice.call(svgEl.querySelectorAll(defTags[t]))
          : [];
      for (let i = 0; i < nodes.length; i += 1) {
        const el = nodes[i];
        if (!el || typeof el.getAttribute !== 'function' || typeof el.setAttribute !== 'function') continue;
        const oldId = el.getAttribute('id') || el.id || null;
        if (!oldId) continue;
        const newId = oldId + suffix;
        idMap[oldId] = newId;
        el.setAttribute('id', newId);
      }
    }
    if (Object.keys(idMap).length === 0) return idMap;
    const allNodes = collectAllElements(svgEl);
    const refAttrs = ['clip-path', 'fill', 'stroke'];
    for (let i = 0; i < allNodes.length; i += 1) {
      const el = allNodes[i];
      if (!el || typeof el.getAttribute !== 'function' || typeof el.setAttribute !== 'function') continue;
      for (let a = 0; a < refAttrs.length; a += 1) {
        const attrName = refAttrs[a];
        const val = el.getAttribute(attrName);
        if (!val || val.indexOf('url(#') === -1) continue;
        const updated = val.replace(/url\(#([^)]+)\)/g, function (m, refId) {
          return Object.prototype.hasOwnProperty.call(idMap, refId) ? 'url(#' + idMap[refId] + ')' : m;
        });
        if (updated !== val) {
          el.setAttribute(attrName, updated);
        }
      }
    }
    return idMap;
  }

  function applyExpressionToSvg(svgEl, planetId, expressionId, extraPacks) {
    const slot = svgEl.querySelector('#face-slot');
    if (!slot) {
      throw new Error('SVG missing #face-slot for planet: ' + String(planetId));
    }
    svgEl.querySelectorAll('#layer-ring-back .expr-back, #layer-ring-back .orbit-actor:not(.permanent-moon):not(.earth-companion-moon), #layer-surface .expr-surface').forEach(function (el) {
      el.remove();
    });
    const layers = composeExpressionLayers(
      planetId,
      expressionId,
      {
        center: slot.getAttribute('data-center'),
        orientation: slot.getAttribute('data-orientation'),
      },
      extraPacks
    );
    const doc = svgEl.ownerDocument || (typeof document !== 'undefined' ? document : null);
    replaceOrAppendSvgMarkup(doc, svgEl.querySelector('#layer-ring-back'), layers.backXml, false);
    replaceOrAppendSvgMarkup(doc, svgEl.querySelector('#layer-surface'), layers.surfaceXml, false);
    replaceOrAppendSvgMarkup(doc, slot, layers.faceXml, true);
    svgEl.setAttribute('data-expression', layers.resolvedId);
    svgEl.setAttribute('data-planet', planetId);
    const rawKey = String(expressionId);
    if (Object.prototype.hasOwnProperty.call(shared.THYCA_STATE_MAP, rawKey)) {
      svgEl.setAttribute('data-thyca-state', rawKey);
    } else if (Object.prototype.hasOwnProperty.call(shared.SHARED_EXPRESSIONS, layers.resolvedId)) {
      const mappedState = shared.SHARED_EXPRESSIONS[layers.resolvedId].thycaStates[0];
      if (mappedState) {
        svgEl.setAttribute('data-thyca-state', mappedState);
      } else {
        svgEl.removeAttribute('data-thyca-state');
      }
    } else {
      svgEl.removeAttribute('data-thyca-state');
    }
    return layers.resolvedId;
  }

  function extractAttr(attrText, attrName) {
    const match = attrText.match(new RegExp(attrName + '="([^"]*)"'));
    return match ? match[1] : null;
  }

  function appendInsideGroupById(svgText, groupId, innerXml) {
    if (!innerXml) return svgText;
    const startRe = new RegExp('<g\\b[^>]*\\bid="' + groupId + '"[^>]*>');
    const startMatch = startRe.exec(svgText);
    if (!startMatch) {
      throw new Error('Missing <g id="' + groupId + '">');
    }
    const openEnd = startMatch.index + startMatch[0].length;
    if (startMatch[0].endsWith('/>')) {
      return (
        svgText.slice(0, openEnd - 2) +
        '>' +
        innerXml +
        '</g>' +
        svgText.slice(openEnd)
      );
    }
    const tagRe = /<\/?g\b[^>]*>/g;
    tagRe.lastIndex = openEnd;
    let depth = 1;
    let m;
    while ((m = tagRe.exec(svgText)) !== null) {
      const token = m[0];
      if (token.startsWith('</g')) {
        depth -= 1;
        if (depth === 0) {
          return svgText.slice(0, m.index) + innerXml + svgText.slice(m.index);
        }
      } else if (!token.endsWith('/>')) {
        depth += 1;
      }
    }
    throw new Error('Unbalanced <g> tags inside id="' + groupId + '"');
  }

  function composeSvgString(planetId, baseSvgText, expressionId, extraPacks) {
    const slotRe = /<g\b([^>]*\bid="face-slot"[^>]*)><\/g>/;
    const match = baseSvgText.match(slotRe);
    if (!match) {
      throw new Error('Empty <g id="face-slot"></g> not found for planet: ' + String(planetId));
    }
    const attrs = match[1];
    const layers = composeExpressionLayers(
      planetId,
      expressionId,
      {
        center: extractAttr(attrs, 'data-center'),
        orientation: extractAttr(attrs, 'data-orientation'),
      },
      extraPacks
    );
    let out = baseSvgText.replace(slotRe, '<g' + attrs + '>' + layers.faceXml + '</g>');
    out = appendInsideGroupById(out, 'layer-ring-back', layers.backXml);
    out = appendInsideGroupById(out, 'layer-surface', layers.surfaceXml);
    return out;
  }

  return {
    PLANET_FACE_CONFIG: PLANET_FACE_CONFIG,
    resolveExpressionId: resolveExpressionId,
    getExpressionDef: getExpressionDef,
    composeExpressionLayers: composeExpressionLayers,
    composeFaceMarkup: composeFaceMarkup,
    scopeSvgIds: scopeSvgIds,
    applyExpressionToSvg: applyExpressionToSvg,
    composeSvgString: composeSvgString,
  };
});

(function (root, factory) {
  'use strict';
  const isNode = typeof module === 'object' && module.exports;
  const orbits = isNode ? require('./orbits.js') : root.SolarOrbitSystem;
  const api = factory(orbits);
  if (isNode) {
    module.exports = api;
  }
  if (root) {
    root.SolarAvatarMotion = api;
  }
})(typeof globalThis !== 'undefined' ? globalThis : this, function (orbits) {
  'use strict';

  const THYCA_STATES = [
    'idle',
    'waiting',
    'thinking',
    'working',
    'writing',
    'done',
    'confused',
    'error',
    'mention',
    'offline',
    'group',
  ];

  const IDLE_MODES = [
    'look',
    'peek',
    'hum',
    'dream',
    'stretch',
    'sleepy',
    'wink',
    'spark',
    'shy',
  ];

  const IDLE_CATALOG = {
    look: {
      id: 'look',
      labelVi: 'Ngó quanh',
      hintVi: 'Đảo mắt quan sát xung quanh',
      durationMs: 3600,
      weight: 18,
    },
    peek: {
      id: 'peek',
      labelVi: 'Ngó nghiêng',
      hintVi: 'Nghiêng đầu liếc sang phải',
      durationMs: 2800,
      weight: 12,
    },
    hum: {
      id: 'hum',
      labelVi: 'Ngân nga',
      hintVi: 'Đung đưa vui vẻ, mắt híp nhẹ',
      durationMs: 3200,
      weight: 14,
    },
    dream: {
      id: 'dream',
      labelVi: 'Mơ màng',
      hintVi: 'Ngước nhìn mơ mộng lên cao',
      durationMs: 3800,
      weight: 12,
    },
    stretch: {
      id: 'stretch',
      labelVi: 'Vươn vai',
      hintVi: 'Giãn mình thư giãn, nheo mắt',
      durationMs: 2200,
      weight: 8,
    },
    sleepy: {
      id: 'sleepy',
      labelVi: 'Buồn ngủ',
      hintVi: 'Mắt lim dim gật gù nhẹ',
      durationMs: 3400,
      weight: 10,
    },
    wink: {
      id: 'wink',
      labelVi: 'Nháy mắt',
      hintVi: 'Nháy mắt trái tinh nghịch',
      durationMs: 1400,
      weight: 10,
    },
    spark: {
      id: 'spark',
      labelVi: 'Nảy ý tưởng',
      hintVi: 'Mắt sáng bừng chợt nảy ý hay',
      durationMs: 1600,
      weight: 8,
    },
    shy: {
      id: 'shy',
      labelVi: 'Ngại ngùng',
      hintVi: 'E thẹn né nhẹ, má ửng hồng',
      durationMs: 2600,
      weight: 8,
    },
  };

  const STATE_MOTION_CONFIG = {
    idle: {
      labelVi: 'Rảnh rỗi · Thở nhẹ & ngó quanh',
      trackWeight: 1.0,
      restGazeX: 0,
      restGazeY: 0,
      scanMode: 'wander',
    },
    waiting: {
      labelVi: 'Đang chờ · Nhịp thở chậm',
      trackWeight: 0.75,
      restGazeX: 0,
      restGazeY: 0,
      scanMode: 'none',
    },
    thinking: {
      labelVi: 'Suy nghĩ · Liếc góc trên phải',
      trackWeight: 0.35,
      restGazeX: 1.6,
      restGazeY: -1.4,
      scanMode: 'think',
    },
    working: {
      labelVi: 'Đang làm việc · Quét ngang tập trung',
      trackWeight: 0.25,
      restGazeX: 0,
      restGazeY: 0.1,
      scanMode: 'work',
    },
    writing: {
      labelVi: 'Đang viết · Lướt mắt trái sang phải',
      trackWeight: 0.2,
      restGazeX: 0,
      restGazeY: 0.25,
      scanMode: 'write',
    },
    done: {
      labelVi: 'Hoàn thành · Nhảy vui & lấp lánh',
      trackWeight: 0.85,
      restGazeX: 0,
      restGazeY: -0.35,
      scanMode: 'none',
    },
    confused: {
      labelVi: 'Bối rối · Nghiêng đầu & đổ mồ hôi',
      trackWeight: 0.45,
      restGazeX: -0.5,
      restGazeY: -0.4,
      scanMode: 'wander',
    },
    error: {
      labelVi: 'Báo lỗi · Lắc đầu X_X',
      trackWeight: 0,
      restGazeX: 0,
      restGazeY: 0,
      scanMode: 'none',
    },
    mention: {
      labelVi: 'Được gọi tên · Giật mình !',
      trackWeight: 1.0,
      restGazeX: 0,
      restGazeY: 0,
      scanMode: 'none',
    },
    offline: {
      labelVi: 'Ngoại tuyến · Ngủ say zZz',
      trackWeight: 0,
      restGazeX: 0,
      restGazeY: 0,
      scanMode: 'none',
    },
    group: {
      labelVi: 'Họp nhóm · Liếc nhìn đồng đội',
      trackWeight: 0.45,
      restGazeX: 0,
      restGazeY: 0,
      scanMode: 'group',
    },
  };

  function finiteOr(v, fallback) {
    return typeof v === 'number' && Number.isFinite(v) ? v : fallback;
  }

  function clamp(v, min, max) {
    const n = finiteOr(v, min);
    if (n < min) return min;
    if (n > max) return max;
    return n;
  }

  function lerp(a, b, t) {
    return a + (b - a) * clamp(t, 0, 1);
  }

  function fmt(n) {
    const clean = Math.round(finiteOr(n, 0) * 1000) / 1000;
    return Object.is(clean, -0) ? '0' : String(clean);
  }

  function randRange(min, max) {
    return min + Math.random() * (max - min);
  }

  function nowFallback() {
    if (typeof performance !== 'undefined' && typeof performance.now === 'function') {
      return performance.now();
    }
    return Date.now();
  }

  function isReducedMotion() {
    if (typeof window === 'undefined' || typeof window.matchMedia !== 'function') {
      return false;
    }
    try {
      return Boolean(window.matchMedia('(prefers-reduced-motion: reduce)').matches);
    } catch (e) {
      return false;
    }
  }

  function hasAttr(el, name) {
    return Boolean(el && typeof el.getAttribute === 'function' && el.getAttribute(name) !== null);
  }

  function getAttr(el, name) {
    if (!el || typeof el.getAttribute !== 'function') return null;
    return el.getAttribute(name);
  }

  function setAttr(el, name, val) {
    if (el && typeof el.setAttribute === 'function') {
      el.setAttribute(name, String(val));
    }
  }

  function removeAttr(el, name) {
    if (el && typeof el.removeAttribute === 'function') {
      el.removeAttribute(name);
    }
  }

  const PLANET_PERSONALITIES = {
    sun: {
      breathRate: 0.96,
      breathAmp: 1.05,
      blinkScale: 1.05,
      idleWeights: { hum: 20, spark: 16, look: 14, wink: 12, dream: 10, peek: 8, stretch: 8, sleepy: 6, shy: 6 },
    },
    mercury: {
      breathRate: 1.32,
      breathAmp: 1.12,
      blinkScale: 0.78,
      idleWeights: { look: 24, peek: 18, spark: 18, wink: 12, hum: 10, stretch: 8, shy: 4, dream: 4, sleepy: 2 },
    },
    venus: {
      breathRate: 0.9,
      breathAmp: 0.96,
      blinkScale: 1.08,
      idleWeights: { wink: 22, hum: 18, dream: 14, shy: 12, look: 12, peek: 8, stretch: 8, spark: 4, sleepy: 2 },
    },
    earth: {
      breathRate: 1.0,
      breathAmp: 1.0,
      blinkScale: 1.0,
      idleWeights: { look: 18, hum: 16, wink: 14, peek: 12, spark: 12, dream: 10, stretch: 8, shy: 6, sleepy: 4 },
    },
    mars: {
      breathRate: 1.16,
      breathAmp: 1.08,
      blinkScale: 0.88,
      idleWeights: { peek: 20, spark: 18, look: 16, stretch: 14, hum: 10, wink: 8, shy: 6, dream: 4, sleepy: 4 },
    },
    jupiter: {
      breathRate: 0.78,
      breathAmp: 0.88,
      blinkScale: 1.24,
      idleWeights: { hum: 22, stretch: 16, sleepy: 16, look: 14, dream: 12, wink: 8, peek: 6, spark: 4, shy: 2 },
    },
    saturn: {
      breathRate: 0.84,
      breathAmp: 0.92,
      blinkScale: 1.18,
      idleWeights: { hum: 20, dream: 18, wink: 14, look: 12, stretch: 10, sleepy: 10, shy: 8, peek: 4, spark: 4 },
    },
    uranus: {
      breathRate: 0.8,
      breathAmp: 0.9,
      blinkScale: 1.22,
      idleWeights: { sleepy: 24, dream: 20, shy: 16, stretch: 12, hum: 10, look: 8, peek: 4, wink: 4, spark: 2 },
    },
    neptune: {
      breathRate: 1.04,
      breathAmp: 1.02,
      blinkScale: 1.04,
      idleWeights: { dream: 22, look: 16, hum: 14, wink: 12, peek: 10, spark: 10, stretch: 8, shy: 4, sleepy: 4 },
    },
    pluto: {
      breathRate: 1.12,
      breathAmp: 1.06,
      blinkScale: 0.92,
      idleWeights: { shy: 24, peek: 18, spark: 16, dream: 14, look: 10, sleepy: 8, hum: 6, wink: 2, stretch: 2 },
    },
  };

  const DEFAULT_PERSONALITY = PLANET_PERSONALITIES.earth;

  function detectPlanetId(svgEl, explicitPlanetId) {
    if (explicitPlanetId && Object.prototype.hasOwnProperty.call(PLANET_PERSONALITIES, explicitPlanetId)) {
      return explicitPlanetId;
    }
    const attrPlanet = getAttr(svgEl, 'data-planet');
    if (attrPlanet && Object.prototype.hasOwnProperty.call(PLANET_PERSONALITIES, attrPlanet)) {
      return attrPlanet;
    }
    const cls = String(getAttr(svgEl, 'class') || '');
    const m = cls.match(/\bplanet-([a-z]+)\b/);
    if (m && Object.prototype.hasOwnProperty.call(PLANET_PERSONALITIES, m[1])) {
      return m[1];
    }
    return null;
  }

  function getPersonality(planetId) {
    return (planetId && PLANET_PERSONALITIES[planetId]) || DEFAULT_PERSONALITY;
  }

  function pickWeightedIdle(excludeMode, planetId) {
    const weights = getPersonality(planetId).idleWeights;
    let total = 0;
    const pool = [];
    for (let i = 0; i < IDLE_MODES.length; i += 1) {
      const id = IDLE_MODES[i];
      if (id === excludeMode) continue;
      const item = IDLE_CATALOG[id];
      const w = (weights && weights[id]) || (item ? item.weight : 1);
      total += w;
      pool.push({ id: id, w: w });
    }
    if (!pool.length) return IDLE_MODES[0];
    let r = Math.random() * total;
    for (let i = 0; i < pool.length; i += 1) {
      r -= pool[i].w;
      if (r <= 0) return pool[i].id;
    }
    return pool[pool.length - 1].id;
  }

  function buildEyeTransform(cx, cy, gx, gy, sx, sy) {
    return (
      'translate(' +
      fmt(cx + gx) +
      ', ' +
      fmt(cy + gy) +
      ') scale(' +
      fmt(sx) +
      ', ' +
      fmt(sy) +
      ') translate(' +
      fmt(-cx) +
      ', ' +
      fmt(-cy) +
      ')'
    );
  }

  function buildMouthTransform(cy, scale) {
    return (
      'translate(0, ' +
      fmt(cy) +
      ') scale(' +
      fmt(scale) +
      ') translate(0, ' +
      fmt(-cy) +
      ')'
    );
  }

  function cloneOrbitSpec(spec) {
    return {
      id: spec.id,
      cx: spec.cx,
      cy: spec.cy,
      radius: spec.radius,
      rx: spec.rx,
      ry: spec.ry,
      inclinationDeg: spec.inclinationDeg,
      tiltDeg: spec.tiltDeg,
      eccentricity: spec.eccentricity,
      direction: spec.direction,
      speed: spec.speed,
      phase: spec.phase,
      phaseDeg: spec.phaseDeg,
      depthScale: spec.depthScale,
      baseX: spec.baseX,
      baseY: spec.baseY,
      alignTangent: spec.alignTangent,
      selfSpinDeg: spec.selfSpinDeg,
      trackEye: spec.trackEye,
    };
  }

  function applyOrbitSpecToRecord(o, spec) {
    o.id = spec.id;
    o.cx = spec.cx;
    o.cy = spec.cy;
    o.radius = spec.radius;
    o.rx = spec.rx;
    o.ry = spec.ry;
    o.inclinationDeg = spec.inclinationDeg;
    o.tiltDeg = spec.tiltDeg;
    o.eccentricity = spec.eccentricity;
    o.direction = spec.direction;
    o.speed = spec.speed;
    o.phase = spec.phase;
    o.phaseDeg = spec.phaseDeg;
    o.depthScale = spec.depthScale;
    o.baseX = spec.baseX;
    o.baseY = spec.baseY;
    o.alignTangent = spec.alignTangent;
    o.selfSpinDeg = spec.selfSpinDeg;
    o.trackEye = spec.trackEye;
  }

  function describeParent(el) {
    if (!el) return '';
    return String(getAttr(el, 'id') || getAttr(el, 'class') || '');
  }

  function reparentNode(el, targetParent, currentParent) {
    if (!el || !targetParent || typeof targetParent.appendChild !== 'function') {
      return currentParent || null;
    }
    const liveParent = el.parentNode || el.parentElement || currentParent || null;
    if (liveParent !== targetParent) {
      targetParent.appendChild(el);
    }
    return targetParent;
  }

  function createController(options) {
    const opts = options || {};
    let enabled = opts.enabled !== undefined ? Boolean(opts.enabled) : true;
    let gazeEnabled = opts.gazeEnabled !== undefined ? Boolean(opts.gazeEnabled) : true;
    let rareSignatureIdle = opts.rareSignatureIdle !== undefined ? Boolean(opts.rareSignatureIdle) : true;
    const rareIdleChance = Number.isFinite(opts.rareIdleChance) ? clamp(opts.rareIdleChance, 0, 1) : 0.12;
    const rareIdleDurationMs = Number.isFinite(opts.rareIdleDurationMs) ? Math.max(800, opts.rareIdleDurationMs) : 2600;
    const manualLoop = Boolean(opts.manualLoop);
    const onStatusChange = typeof opts.onStatusChange === 'function' ? opts.onStatusChange : null;
    const onRareIdle = typeof opts.onRareIdle === 'function' ? opts.onRareIdle : null;
    const onPet = typeof opts.onPet === 'function' ? opts.onPet : null;
    const onPokeCombo = typeof opts.onPokeCombo === 'function' ? opts.onPokeCombo : null;

    const instances = new Map();
    const pointer = {
      active: false,
      x: 0,
      y: 0,
      lastMoveAt: -Infinity,
      stampPending: false,
    };
    const focus = {
      active: false,
      x: 0,
      y: 0,
      setAt: -Infinity,
      until: -Infinity,
      excludeSvg: null,
      pendingDurationMs: 0,
    };

    let rafId = null;
    let destroyed = false;
    let lastStepAt = null;
    let seq = 0;

    function applyIdleAttr(svgEl, mode) {
      if (mode) {
        setAttr(svgEl, 'data-idle', mode);
        if (svgEl && svgEl.dataset && svgEl.dataset.idle !== mode) {
          svgEl.dataset.idle = mode;
        }
      } else {
        removeAttr(svgEl, 'data-idle');
        if (svgEl && svgEl.dataset && Object.prototype.hasOwnProperty.call(svgEl.dataset, 'idle')) {
          delete svgEl.dataset.idle;
        }
      }
    }

    function resetDomTransforms(inst) {
      for (let i = 0; i < inst.eyes.length; i += 1) {
        removeAttr(inst.eyes[i].el, 'transform');
      }
      if (inst.mouthEl) {
        removeAttr(inst.mouthEl, 'transform');
      }
      for (let i = 0; i < inst.orbits.length; i += 1) {
        const o = inst.orbits[i];
        if (o.initialTransform !== null) {
          setAttr(o.el, 'transform', o.initialTransform);
        } else {
          removeAttr(o.el, 'transform');
        }
        const restoreParent = o.initialParent || o.frontParent;
        if (restoreParent) {
          o.currentParent = reparentNode(o.el, restoreParent, o.currentParent);
        }
        const sample0 = orbits.sampleOrbit(o, 0);
        o.inFront = sample0.inFront;
        o.px = Number(fmt(sample0.px));
        o.py = Number(fmt(sample0.py));
        o.z = Number(fmt(sample0.z));
        o.scale = Number(fmt(sample0.scale));
        o.angleDeg = Number(fmt(sample0.angleDeg));
        o.parentId = describeParent(o.currentParent);
      }
      if (inst.container && inst.container.style) {
        inst.container.style.transform = '';
      }
      if (inst.bodyPose) {
        inst.bodyPose.tx = 0;
        inst.bodyPose.ty = 0;
        inst.bodyPose.rot = 0;
        inst.bodyPose.sx = 1;
        inst.bodyPose.sy = 1;
      }
    }

    function notifyStatus(inst) {
      if (!onStatusChange) return;
      onStatusChange(inst.svgEl, getInstanceState(inst.svgEl));
    }

    function queryInstanceNodes(svgEl, isSignature) {
      const slot = typeof svgEl.querySelector === 'function' ? svgEl.querySelector('#face-slot') : null;
      const backLayer = typeof svgEl.querySelector === 'function' ? svgEl.querySelector('#layer-ring-back') : null;
      const ringFrontLayer = typeof svgEl.querySelector === 'function' ? svgEl.querySelector('#layer-ring-front') : null;
      const overlayLayer = typeof svgEl.querySelector === 'function' ? svgEl.querySelector('.expr-overlay') : null;
      const orientationDeg = finiteOr(Number(getAttr(slot, 'data-orientation')), 0);
      const rawEyes =
        typeof svgEl.querySelectorAll === 'function'
          ? Array.prototype.slice.call(svgEl.querySelectorAll('.eye-group'))
          : [];
      const eyes = rawEyes.map(function (el) {
        const cls = String(getAttr(el, 'class') || '');
        const isLeft = cls.indexOf('eye-left') !== -1;
        const isRight = cls.indexOf('eye-right') !== -1;
        const rawEyeCx = getAttr(el, 'data-eye-cx');
        const rawEyeCy = getAttr(el, 'data-eye-cy');
        const cx = rawEyeCx !== null ? finiteOr(Number(rawEyeCx), 0) : isLeft ? -18 : isRight ? 18 : 0;
        const cy = rawEyeCy !== null ? finiteOr(Number(rawEyeCy), -1.5) : -1.5;
        const blinkable = getAttr(el, 'data-blinkable') === 'true';
        const rawRange = getAttr(el, 'data-gaze-range');
        const defaultRange = isSignature ? 2.4 : 3.0;
        const gazeRange = rawRange !== null ? finiteOr(Number(rawRange), defaultRange) : defaultRange;
        return {
          el: el,
          isLeft: isLeft,
          cx: cx,
          cy: cy,
          blinkable: blinkable,
          gazeRange: clamp(gazeRange, 0, 8),
        };
      });
      const mouthEl = typeof svgEl.querySelector === 'function' ? svgEl.querySelector('.mouth-group') : null;
      const rawMouthCy = mouthEl ? getAttr(mouthEl, 'data-mouth-cy') : null;
      const mouthCy = rawMouthCy !== null ? finiteOr(Number(rawMouthCy), 4.0) : 4.0;
      const rawOrbits =
        typeof svgEl.querySelectorAll === 'function'
          ? Array.prototype.slice.call(svgEl.querySelectorAll('.orbit-actor'))
          : [];
      const orbitsList = rawOrbits.map(function (el, idx) {
        const spec = orbits.readOrbitSpecFromElement(el);
        if (!spec.id) {
          spec.id = 'orbit-' + (idx + 1);
        }
        const cls = String(getAttr(el, 'class') || '');
        const isPermanentMoon =
          cls.indexOf('permanent-moon') !== -1 || cls.indexOf('earth-companion-moon') !== -1;
        const liveParent = el.parentNode || el.parentElement || null;
        const frontParent = isPermanentMoon
          ? ringFrontLayer || liveParent
          : liveParent && liveParent === ringFrontLayer
            ? ringFrontLayer
            : overlayLayer || ringFrontLayer || (liveParent !== backLayer ? liveParent : null) || liveParent;
        const initialTransform = getAttr(el, 'transform');
        const sample0 = orbits.sampleOrbit(spec, 0);
        const initialParent = isPermanentMoon
          ? sample0.inFront
            ? frontParent
            : backLayer || frontParent
          : liveParent || frontParent;
        const rec = {
          el: el,
          isPermanentMoon: isPermanentMoon,
          originAt: null,
          initialSpec: cloneOrbitSpec(spec),
          initialTransform: initialTransform,
          initialParent: initialParent,
          frontParent: frontParent,
          currentParent: liveParent || initialParent,
          inFront: sample0.inFront,
          px: Number(fmt(sample0.px)),
          py: Number(fmt(sample0.py)),
          z: Number(fmt(sample0.z)),
          scale: Number(fmt(sample0.scale)),
          angleDeg: Number(fmt(sample0.angleDeg)),
          parentId: describeParent(liveParent || initialParent),
        };
        applyOrbitSpecToRecord(rec, spec);
        return rec;
      });
      return {
        orientationDeg: orientationDeg,
        eyes: eyes,
        mouthEl: mouthEl,
        mouthCy: mouthCy,
        backLayer: backLayer,
        orbits: orbitsList,
        hasCompanionMoon: Boolean(
          typeof svgEl.querySelector === 'function' && svgEl.querySelector('.earth-companion-moon')
        ),
      };
    }

    function stopLoop() {
      if (rafId !== null && typeof cancelAnimationFrame === 'function') {
        cancelAnimationFrame(rafId);
      }
      rafId = null;
    }

    function scheduleLoop() {
      if (destroyed || manualLoop || !enabled || instances.size === 0) return;
      if (rafId !== null) return;
      if (typeof requestAnimationFrame !== 'function') return;
      rafId = requestAnimationFrame(function (ts) {
        rafId = null;
        if (destroyed || !enabled || instances.size === 0) return;
        if (typeof document !== 'undefined' && document.hidden) {
          lastStepAt = null;
          scheduleLoop();
          return;
        }
        step(ts);
        scheduleLoop();
      });
    }

    function computeBlinkScale(inst, now) {
      if (now < inst.pokeUntil) {
        inst.blinkPhase = 'idle';
        inst.pendingDoubleBlink = false;
        return 1;
      }
      if (inst.blinkPhase === 'idle') {
        if (now >= inst.nextBlinkAt) {
          inst.blinkPhase = 'closing';
          inst.blinkPhaseStart = now;
          inst.pendingDoubleBlink = Math.random() < 0.2;
        }
        return 1;
      }
      const elapsed = Math.max(0, now - inst.blinkPhaseStart);
      if (inst.blinkPhase === 'closing') {
        if (elapsed >= 68) {
          inst.blinkPhase = 'hold';
          inst.blinkPhaseStart = now;
          return 0.08;
        }
        return lerp(1, 0.08, elapsed / 68);
      }
      if (inst.blinkPhase === 'hold') {
        if (elapsed >= 36) {
          inst.blinkPhase = 'opening';
          inst.blinkPhaseStart = now;
        }
        return 0.08;
      }
      if (inst.blinkPhase === 'opening') {
        if (elapsed >= 96) {
          if (inst.pendingDoubleBlink) {
            inst.pendingDoubleBlink = false;
            inst.blinkPhase = 'double-wait';
            inst.blinkPhaseStart = now;
          } else {
            inst.blinkPhase = 'idle';
            const blinkMult = getPersonality(inst.planetId).blinkScale || 1;
            inst.nextBlinkAt = now + randRange(2400, 5400) * blinkMult;
          }
          return 1;
        }
        return lerp(0.08, 1, elapsed / 96);
      }
      if (inst.blinkPhase === 'double-wait') {
        if (elapsed >= 150) {
          inst.blinkPhase = 'closing';
          inst.blinkPhaseStart = now;
        }
        return 1;
      }
      inst.blinkPhase = 'idle';
      return 1;
    }

    function updateIdleMoment(inst, now) {
      if (inst.state !== 'idle') {
        if (inst.activeIdleMode !== null) {
          inst.activeIdleMode = null;
          applyIdleAttr(inst.svgEl, null);
          notifyStatus(inst);
        }
        return null;
      }
      if (inst.lockedIdleMode) {
        if (inst.activeIdleMode !== inst.lockedIdleMode) {
          inst.activeIdleMode = inst.lockedIdleMode;
          inst.idleStartedAt = now;
          applyIdleAttr(inst.svgEl, inst.activeIdleMode);
          notifyStatus(inst);
        }
        return inst.activeIdleMode;
      }
      if (!inst.autoIdle) {
        if (inst.activeIdleMode !== null) {
          inst.activeIdleMode = null;
          applyIdleAttr(inst.svgEl, null);
          notifyStatus(inst);
        }
        return null;
      }
      if (inst.activeIdleMode !== null) {
        if (now >= inst.idleEndsAt) {
          inst.lastIdleMode = inst.activeIdleMode;
          inst.activeIdleMode = null;
          inst.nextIdleAt = now + randRange(6500, 12500);
          applyIdleAttr(inst.svgEl, null);
          notifyStatus(inst);
        }
        return inst.activeIdleMode;
      }
      if (now >= inst.nextIdleAt) {
        if (
          rareSignatureIdle &&
          onRareIdle &&
          inst.planetId &&
          !inst.rareActive &&
          !isReducedMotion() &&
          now >= inst.nextRareIdleAt &&
          Math.random() < rareIdleChance
        ) {
          inst.rareActive = true;
          inst.nextRareIdleAt = now + 26000;
          inst.nextIdleAt = now + randRange(7500, 13000);
          onRareIdle(inst.svgEl, inst.planetId, rareIdleDurationMs);
          return null;
        }
        const picked = pickWeightedIdle(inst.lastIdleMode, inst.planetId);
        const meta = IDLE_CATALOG[picked];
        inst.activeIdleMode = picked;
        inst.idleStartedAt = now;
        inst.idleEndsAt = now + (meta ? meta.durationMs : 2800);
        applyIdleAttr(inst.svgEl, picked);
        notifyStatus(inst);
        return picked;
      }
      return null;
    }

    function computeStateGaze(inst, cfg, now, tSec) {
      const mode = cfg.scanMode;
      if (mode === 'think') {
        return {
          x: cfg.restGazeX + Math.sin(tSec * 1.15 + inst.phaseOffset) * 0.35,
          y: cfg.restGazeY + Math.cos(tSec * 0.85 + inst.phaseOffset) * 0.25,
        };
      }
      if (mode === 'work') {
        return {
          x: Math.sin(tSec * 3.8 + inst.phaseOffset) * 2.0,
          y: cfg.restGazeY,
        };
      }
      if (mode === 'write') {
        const cycle = (((tSec * 0.72 + inst.phaseOffset * 0.2) % 1) + 1) % 1;
        const x = cycle < 0.78 ? -1.8 + (cycle / 0.78) * 3.6 : 1.8 - ((cycle - 0.78) / 0.22) * 3.6;
        return { x: x, y: cfg.restGazeY };
      }
      if (mode === 'group') {
        if (now >= inst.nextGroupGlanceAt) {
          const targets = [
            [-2.4, -0.25],
            [2.4, -0.25],
            [0, -0.15],
            [-1.8, 0.45],
            [1.8, 0.45],
          ];
          const pick = targets[Math.floor(Math.random() * targets.length)];
          inst.groupTargetX = pick[0];
          inst.groupTargetY = pick[1];
          inst.nextGroupGlanceAt = now + randRange(1100, 2200);
        }
        return { x: inst.groupTargetX, y: inst.groupTargetY };
      }
      if (mode === 'wander') {
        if (now >= inst.nextWanderAt) {
          inst.wanderTargetX = randRange(-2.1, 2.1);
          inst.wanderTargetY = randRange(-1.1, 0.9);
          inst.nextWanderAt = now + randRange(1800, 3800);
        }
        return { x: cfg.restGazeX + inst.wanderTargetX, y: cfg.restGazeY + inst.wanderTargetY };
      }
      return { x: cfg.restGazeX, y: cfg.restGazeY };
    }

    function computeWorldPointOffset(inst, targetX, targetY) {
      if (!inst.svgEl || typeof inst.svgEl.getBoundingClientRect !== 'function') {
        return null;
      }
      const rect = inst.svgEl.getBoundingClientRect();
      if (!rect || !Number.isFinite(rect.left) || !Number.isFinite(rect.top)) {
        return null;
      }
      const w = finiteOr(rect.width, 0);
      const h = finiteOr(rect.height, 0);
      if (w <= 0 && h <= 0) return null;
      const rcx = rect.left + w * 0.5;
      const rcy = rect.top + h * 0.5;
      const dx = targetX - rcx;
      const dy = targetY - rcy;
      const dist = Math.hypot(dx, dy);
      if (!Number.isFinite(dist) || dist < 0.001) {
        return { x: 0, y: 0 };
      }
      const radius = Math.max(120, Math.min(340, Math.max(w, h) * 2.1));
      const mag = Math.min(1, dist / radius);
      return {
        x: (dx / dist) * mag,
        y: (dy / dist) * mag,
      };
    }

    function computeOrientedGaze(inst, targetX, targetY) {
      const world = computeWorldPointOffset(inst, targetX, targetY);
      if (!world) return null;
      const rad = (-inst.orientationDeg * Math.PI) / 180;
      const cosR = Math.cos(rad);
      const sinR = Math.sin(rad);
      return {
        x: world.x * cosR - world.y * sinR,
        y: world.x * sinR + world.y * cosR,
      };
    }

    function computePointerGaze(inst) {
      return computeOrientedGaze(inst, pointer.x, pointer.y);
    }

    function computeFocusGaze(inst) {
      return computeOrientedGaze(inst, focus.x, focus.y);
    }

    function computeTargetBodyPose(inst, now, activeIdleMode) {
      const t = now * 0.001;
      const ph = inst.phaseOffset || 0;
      const out = { tx: 0, ty: 0, rot: 0, sx: 1, sy: 1 };

      if (now < inst.petUntil && inst.state !== 'offline' && inst.state !== 'error') {
        const w = Math.sin(t * 7.2 + ph);
        out.ty = -1.6 + 1.0 * w;
        out.rot = 2.6 * Math.sin(t * 4.1 + ph);
        out.sx = 1.024 + 0.012 * w;
        out.sy = 0.976 - 0.012 * w;
        return out;
      }

      if (inst.signatureMode) {
        const expr = inst.expression || '';
        if (expr === 'sun/flare' || expr === 'sun/solar-flare') {
          const w = 0.5 - 0.5 * Math.cos(t * 2.42 + ph);
          out.ty = -2.2 * w;
          out.sx = 1 + 0.02 * w;
          out.sy = 1 - 0.015 * w;
          return out;
        }
        if (expr === 'mercury/baked-freeze') {
          const cyc = ((t * 0.36 + ph * 0.1) % 1 + 1) % 1;
          if (cyc > 0.72) {
            const s = Math.sin((cyc - 0.72) * 56);
            out.tx = 1.6 * s;
            out.rot = 1.1 * s;
          }
          return out;
        }
        if (expr === 'mercury/speed-orbit') {
          const w = 0.5 - 0.5 * Math.cos(t * 5.0 + ph);
          out.tx = 2.0 * w;
          out.ty = -1.8 * w;
          out.rot = 2.2 * w;
          return out;
        }
        if (expr === 'venus/sauna-diva') {
          const w = Math.sin(t * 1.5 + ph);
          out.ty = -1.1 * w;
          out.rot = -1.4 * w;
          out.sx = 1 + 0.016 * w;
          out.sy = 1 - 0.014 * w;
          return out;
        }
        if (expr === 'venus/retrograde') {
          out.ty = -1.0 * (0.5 - 0.5 * Math.cos(t * 1.75 + ph));
          out.rot = 2.8 * Math.sin(t * 1.75 + ph);
          return out;
        }
        if (expr === 'earth/satellite-swarm') {
          out.ty = -1.0 + 1.1 * Math.cos(t * 1.36 + ph);
          out.rot = 1.5 * Math.sin(t * 1.36 + ph);
          return out;
        }
        if (expr === 'mars/dust-storm' || expr === 'mars/hold-air') {
          out.tx = 1.2 * Math.sin(t * 3.1 + ph);
          out.ty = -1.0 * (0.5 - 0.5 * Math.cos(t * 2.2 + ph));
          out.rot = 1.6 * Math.sin(t * 2.2 + ph);
          return out;
        }
        if (expr === 'jupiter/bruised') {
          out.ty = -0.8 * Math.sin(t * 1.6 + ph);
          out.rot = 1.8 * Math.sin(t * 1.6 + ph);
          return out;
        }
        if (expr === 'uranus/stink-puff') {
          out.tx = -1.4 * Math.sin(t * 2.1 + ph);
          out.rot = -2.1 * Math.sin(t * 2.1 + ph);
          return out;
        }
        if (expr === 'neptune/supersonic') {
          const w = 0.5 - 0.5 * Math.cos(t * 3.4 + ph);
          out.tx = -2.1 * w;
          out.ty = -0.7 * w;
          out.rot = -2.2 * w;
          return out;
        }
        if (expr === 'pluto/pout-heart') {
          const w = 0.5 - 0.5 * Math.cos(t * 1.9 + ph);
          out.ty = -1.0 * w;
          out.sx = 1 + 0.03 * w;
          out.sy = 1 - 0.022 * w;
          out.rot = -1.4 * Math.sin(t * 1.9 + ph);
          return out;
        }
        const bSig = 0.5 - 0.5 * Math.cos(t * 1.43 + ph);
        out.ty = -1.8 * bSig;
        out.sx = 1 + 0.016 * bSig;
        out.sy = 1 - 0.014 * bSig;
        return out;
      }

      if (inst.state === 'idle' && activeIdleMode) {
        if (activeIdleMode === 'peek') {
          out.tx = 4.0;
          out.rot = 4.0;
          return out;
        }
        if (activeIdleMode === 'hum') {
          out.ty = -1.0 + 1.4 * Math.cos(t * 3.8);
          out.rot = 3.2 * Math.sin(t * 1.9);
          return out;
        }
        if (activeIdleMode === 'dream') {
          out.ty = -2.2 + 1.4 * Math.sin(t * 1.5);
          out.rot = 2.6 * Math.sin(t * 1.1);
          return out;
        }
        if (activeIdleMode === 'stretch') {
          const u = clamp((now - inst.idleStartedAt) / 2200, 0, 1);
          if (u < 0.22) {
            const f = u / 0.22;
            out.ty = 2.0 * f;
            out.sx = 1 + 0.05 * f;
            out.sy = 1 - 0.06 * f;
          } else if (u < 0.65) {
            const f = Math.sin(((u - 0.22) / 0.43) * Math.PI);
            out.ty = -5.2 * f;
            out.sx = 1 - 0.06 * f;
            out.sy = 1 + 0.08 * f;
          }
          return out;
        }
        if (activeIdleMode === 'sleepy') {
          const w = 0.5 - 0.5 * Math.cos(t * 1.85);
          out.ty = 3.4 * w;
          out.rot = 5.0 * w;
          out.sx = 1 + 0.025 * w;
          out.sy = 1 - 0.032 * w;
          return out;
        }
        if (activeIdleMode === 'wink') {
          out.rot = -3.4;
          return out;
        }
        if (activeIdleMode === 'shy') {
          out.tx = -4.6;
          out.sx = 0.98;
          out.sy = 0.99;
          return out;
        }
      }

      const persona = getPersonality(inst.planetId);
      const bRate = persona.breathRate || 1;
      const bAmp = persona.breathAmp || 1;

      if (inst.expression === 'scared') {
        const s = Math.sin(t * 14 + ph);
        out.tx = 0.45 * s;
        out.ty = -0.35 + 0.35 * Math.abs(s);
        out.rot = 0.4 * s;
        return out;
      }
      if (inst.expression === 'angry') {
        const w = 0.5 - 0.5 * Math.cos(t * 3.6 + ph);
        out.ty = -0.8 * w;
        out.sx = 1 + 0.028 * w;
        out.sy = 1 - 0.022 * w;
        out.rot = -1.6 * Math.sin(t * 3.6 + ph);
        return out;
      }
      if (inst.expression === 'love') {
        const w = 0.5 - 0.5 * Math.cos(t * 2.8 + ph);
        out.ty = -2.2 * w;
        out.rot = 2.4 * Math.sin(t * 1.6 + ph);
        return out;
      }

      if (inst.state === 'waiting') {
        out.ty = (-0.8 + 1.2 * Math.cos(t * 1.31 * bRate + ph)) * bAmp;
        out.rot = 1.6 * Math.sin(t * 1.31 * bRate + ph);
        return out;
      }
      if (inst.state === 'thinking') {
        const w = 0.5 - 0.5 * Math.cos(t * 2.0 + ph);
        out.ty = -1.6 * w;
        out.rot = -2.2 - 2.1 * w;
        return out;
      }
      if (inst.state === 'working') {
        const w = Math.sin(t * 8.4 + ph);
        out.ty = -0.8 - 1.5 * w;
        out.sx = 1 - 0.016 * w;
        out.sy = 1 + 0.019 * w;
        return out;
      }
      if (inst.state === 'writing') {
        out.tx = 1.6 * Math.sin(t * 5.2 + ph);
        out.ty = -0.4 + 0.7 * Math.cos(t * 5.2 + ph);
        out.rot = 2.1 * Math.sin(t * 5.2 + ph);
        return out;
      }
      if (inst.state === 'done') {
        const w = 0.5 - 0.5 * Math.cos(t * 3.1 + ph);
        out.ty = -2.6 * w;
        out.sx = 1 - 0.014 * w;
        out.sy = 1 + 0.018 * w;
        return out;
      }
      if (inst.state === 'confused') {
        out.ty = -0.7 * (0.5 - 0.5 * Math.cos(t * 1.85 + ph));
        out.rot = 5.4 * Math.sin(t * 1.85 + ph);
        return out;
      }
      if (inst.state === 'offline') {
        const w = 0.5 - 0.5 * Math.cos(t * 1.21 + ph);
        out.ty = 1.8 * w;
        out.rot = -1.0 + 2.5 * w;
        out.sx = 1 + 0.024 * w;
        out.sy = 1 - 0.026 * w;
        return out;
      }
      if (inst.state === 'group') {
        out.ty = -1.5 + 1.8 * Math.cos(t * 6.4 + ph);
        out.rot = 2.8 * Math.sin(t * 3.2 + ph);
        return out;
      }

      const b = 0.5 - 0.5 * Math.cos(t * 1.43 * bRate + ph);
      out.ty = -1.8 * bAmp * b;
      out.sx = 1 + 0.018 * bAmp * b;
      out.sy = 1 - 0.015 * bAmp * b;
      return out;
    }

    function applyTransitionBeat(inst, now, prevState, prevExpr, nextState, nextExpr, transitionOpt) {
      if (!inst || !enabled) return;
      const s = inst.spring;
      const wasAsleep = prevState === 'offline' || prevExpr === 'sleep';
      const isAsleep = nextState === 'offline' || nextExpr === 'sleep';
      const mode = transitionOpt || 'auto';

      if (mode === 'none') return;

      if (wasAsleep && !isAsleep) {
        s.vsy += 1.65;
        s.vy -= 10;
        s.vtilt += (Math.random() < 0.5 ? -1 : 1) * 16;
        inst.eyeScaleLeft.sy = 0.14;
        inst.eyeScaleRight.sy = 0.14;
        inst.eyeScaleLeft.sx = 1.1;
        inst.eyeScaleRight.sx = 1.1;
        inst.wakeUntil = now + 420;
        inst.blinkPhase = 'idle';
        inst.pendingDoubleBlink = false;
        inst.nextBlinkAt = now + 760;
        return;
      }
      if (!wasAsleep && isAsleep) {
        s.vsy -= 0.95;
        s.vy += 6;
        s.vtilt += 9;
        return;
      }
      const fromActiveWork = prevState === 'working' || prevState === 'writing';
      const isVictory =
        (nextState === 'done' && prevState !== 'done') ||
        ((nextExpr === 'excited' || nextExpr === 'love') && prevExpr !== nextExpr && fromActiveWork);
      if (isVictory) {
        s.vsy += fromActiveWork ? 2.9 : 2.5;
        s.vy -= fromActiveWork ? 31 : 26;
        s.vtilt -= fromActiveWork ? 14 : 10;
        inst.victoryUntil = now + 340;
        return;
      }
      const isStartle =
        (nextState === 'mention' && prevState !== 'mention') ||
        (nextState === 'error' && prevState !== 'error') ||
        ((nextExpr === 'alert' || nextExpr === 'scared' || nextExpr === 'error') && prevExpr !== nextExpr);
      if (isStartle) {
        if (nextState === 'error' || nextExpr === 'error') {
          s.vx -= 34;
          s.vtilt -= 22;
        } else {
          s.vsy += 2.35;
          s.vy -= 21;
          s.vtilt -= 13;
        }
        inst.startleUntil = now + 280;
        return;
      }
      if (mode === 'settle' || prevExpr !== nextExpr || prevState !== nextState) {
        s.vsy -= 0.75;
        s.vy += 4;
        if (!isAsleep) {
          inst.eyeScaleLeft.sy = Math.min(inst.eyeScaleLeft.sy, 0.48);
          inst.eyeScaleRight.sy = Math.min(inst.eyeScaleRight.sy, 0.48);
          inst.wakeUntil = Math.max(inst.wakeUntil, now + 180);
        }
      }
    }

    function stepSpring(inst, now, dt, activeIdleMode) {
      const s = inst.spring;
      const k = 195;
      const d = 15.5;

      const ax = -k * s.x - d * s.vx;
      const ay = -k * s.y - d * s.vy;
      const asy = -k * (s.scaleY - 1) - d * s.vsy;
      const atilt = -k * s.tilt - d * s.vtilt;

      s.vx += ax * dt;
      s.vy += ay * dt;
      s.vsy += asy * dt;
      s.vtilt += atilt * dt;

      s.x += s.vx * dt;
      s.y += s.vy * dt;
      s.scaleY += s.vsy * dt;
      s.tilt += s.vtilt * dt;

      const settled =
        Math.abs(s.x) < 0.04 &&
        Math.abs(s.y) < 0.04 &&
        Math.abs(s.scaleY - 1) < 0.0015 &&
        Math.abs(s.tilt) < 0.04 &&
        Math.abs(s.vx) < 0.08 &&
        Math.abs(s.vy) < 0.08 &&
        Math.abs(s.vsy) < 0.01 &&
        Math.abs(s.vtilt) < 0.08;

      if (settled) {
        s.x = 0;
        s.y = 0;
        s.scaleY = 1;
        s.tilt = 0;
        s.vx = 0;
        s.vy = 0;
        s.vsy = 0;
        s.vtilt = 0;
      }

      const targetPose = computeTargetBodyPose(inst, now, activeIdleMode);
      const bp = inst.bodyPose;
      const poseSmooth = clamp(dt * 6.5, 0.06, 1);
      bp.tx = lerp(bp.tx, targetPose.tx, poseSmooth);
      bp.ty = lerp(bp.ty, targetPose.ty, poseSmooth);
      bp.rot = lerp(bp.rot, targetPose.rot, poseSmooth);
      bp.sx = lerp(bp.sx, targetPose.sx, poseSmooth);
      bp.sy = lerp(bp.sy, targetPose.sy, poseSmooth);

      if (inst.container && inst.container.style) {
        const sy = clamp(bp.sy * s.scaleY, 0.74, 1.28);
        const sx = clamp(bp.sx * (2 - s.scaleY), 0.76, 1.26);
        const tx = clamp(bp.tx + s.x, -26, 26);
        const ty = clamp(bp.ty + s.y, -26, 26);
        const rot = clamp(bp.rot + s.tilt, -24, 24);
        const isRest =
          Math.abs(tx) < 0.03 &&
          Math.abs(ty) < 0.03 &&
          Math.abs(rot) < 0.03 &&
          Math.abs(sx - 1) < 0.001 &&
          Math.abs(sy - 1) < 0.001;
        if (isRest) {
          inst.container.style.transform = '';
        } else {
          inst.container.style.transform =
            'translate3d(' +
            fmt(tx) +
            'px, ' +
            fmt(ty) +
            'px, 0) rotate(' +
            fmt(rot) +
            'deg) scale(' +
            fmt(sx) +
            ', ' +
            fmt(sy) +
            ')';
        }
      }
    }

    function applySingleOrbitSample(inst, o, elapsed) {
      const sample = orbits.sampleOrbit(o, elapsed);
      const targetParent = sample.inFront ? o.frontParent : inst.backLayer || o.frontParent;
      if (targetParent) {
        o.currentParent = reparentNode(o.el, targetParent, o.currentParent);
      }
      setAttr(o.el, 'transform', orbits.buildOrbitTransform(sample, o.baseX, o.baseY));
      o.inFront = sample.inFront;
      o.px = Number(fmt(sample.px));
      o.py = Number(fmt(sample.py));
      o.z = Number(fmt(sample.z));
      o.scale = Number(fmt(sample.scale));
      o.angleDeg = Number(fmt(sample.angleDeg));
      o.parentId = describeParent(o.currentParent);
      return sample;
    }

    function stepOrbits(inst, now) {
      if (!inst.orbits || inst.orbits.length === 0) return null;
      let trackedOrbit = null;
      for (let i = 0; i < inst.orbits.length; i += 1) {
        const o = inst.orbits[i];
        const origin = Number.isFinite(o.originAt) ? o.originAt : inst.orbitOriginAt;
        const elapsed = Math.max(0, (now - origin) * 0.001);
        applySingleOrbitSample(inst, o, elapsed);
        if (o.trackEye && !trackedOrbit) {
          trackedOrbit = o;
        }
      }
      return trackedOrbit;
    }

    function computeOrbitEyeGaze(inst, orbit) {
      if (!orbit) return null;
      const dx = orbit.px - orbit.cx;
      const dy = orbit.py - orbit.cy;
      const norm = Math.max(Math.abs(orbit.rx), Math.abs(orbit.ry), 1);
      const nx = clamp(dx / norm, -1, 1);
      const ny = clamp(dy / norm, -1, 1);
      const rad = (-inst.orientationDeg * Math.PI) / 180;
      const cosR = Math.cos(rad);
      const sinR = Math.sin(rad);
      return {
        x: (nx * cosR - ny * sinR) * 3.0,
        y: (nx * sinR + ny * cosR) * 3.0,
      };
    }

    function stepInstance(inst, now, dt, pointerActive, focusActive, reduced) {
      if (!inst.timersSeeded) {
        inst.timersSeeded = true;
        inst.orbitOriginAt = now;
        inst.nextBlinkAt = now + randRange(1200, 4600);
        inst.nextWanderAt = now + randRange(1200, 3200);
        inst.nextGroupGlanceAt = now + randRange(900, 2200);
        inst.nextIdleAt = now + randRange(6500, 12500);
      }
      if (inst.pokePending) {
        inst.pokePending = false;
        inst.pokeStartedAt = now;
        inst.pokeUntil = now + 440;
        inst.nextBlinkAt = now + randRange(2400, 5400);
      }
      if (inst.petPending) {
        inst.petPending = false;
        inst.petStartedAt = now;
        inst.petUntil = now + inst.petDurationMs;
      }
      if (inst.idleStartPending) {
        inst.idleStartPending = false;
        inst.idleStartedAt = now;
      }
      if (reduced) {
        if (inst.petAttrOn) {
          inst.petAttrOn = false;
          removeAttr(inst.svgEl, 'data-pet');
        }
        resetDomTransforms(inst);
        return;
      }

      const petting = now < inst.petUntil && inst.state !== 'offline' && inst.state !== 'error';
      if (petting && !inst.petAttrOn) {
        inst.petAttrOn = true;
        setAttr(inst.svgEl, 'data-pet', 'on');
      } else if (!petting && inst.petAttrOn) {
        inst.petAttrOn = false;
        removeAttr(inst.svgEl, 'data-pet');
        notifyStatus(inst);
      }

      const trackedOrbit = stepOrbits(inst, now);

      if (inst.hasCompanionMoon) {
        const lockMood = getAttr(inst.svgEl, 'data-moon-mood-lock');
        let nextMood = 'happy';
        if (lockMood) {
          nextMood = String(lockMood);
        } else {
          const exprId = String(getAttr(inst.svgEl, 'data-expression') || '');
          const moonRec = inst.orbits.find(function (o) {
            return o.id === 'moon';
          });
          if (
            inst.state === 'offline' ||
            exprId === 'sleep' ||
            inst.activeIdleMode === 'sleepy' ||
            inst.activeIdleMode === 'dream'
          ) {
            nextMood = 'cozy';
          } else if (exprId === 'earth/shield-aurora') {
            nextMood = 'blood';
          } else if (moonRec && moonRec.z < -0.58) {
            nextMood = 'blood';
          }
        }
        if (inst.moonMood !== nextMood) {
          inst.moonMood = nextMood;
          setAttr(inst.svgEl, 'data-moon-mood', nextMood);
        }
      }

      let targetGx = 0;
      let targetGy = 0;
      let leftSx = 1;
      let leftSy = 1;
      let rightSx = 1;
      let rightSy = 1;
      let suppressBlink = Boolean(inst.signatureMode);
      let idleOverridesGaze = false;
      let currentIdleMode = null;

      const useFocusGaze =
        focusActive &&
        gazeEnabled &&
        inst.gaze &&
        inst.svgEl !== focus.excludeSvg &&
        (!pointerActive || focus.setAt >= pointer.lastMoveAt);

      if (inst.signatureMode) {
        if (inst.activeIdleMode !== null) {
          inst.activeIdleMode = null;
          applyIdleAttr(inst.svgEl, null);
        }
        if (useFocusGaze) {
          const fg = computeFocusGaze(inst);
          if (fg) {
            targetGx = fg.x * 3.0;
            targetGy = fg.y * 3.0;
          }
        } else if (pointerActive && gazeEnabled && inst.gaze) {
          const ptr = computePointerGaze(inst);
          if (ptr) {
            targetGx = ptr.x * 3.0;
            targetGy = ptr.y * 3.0;
          }
        } else if (trackedOrbit) {
          const orbGaze = computeOrbitEyeGaze(inst, trackedOrbit);
          if (orbGaze) {
            targetGx = orbGaze.x;
            targetGy = orbGaze.y;
          }
        }
      } else {
        const cfg = STATE_MOTION_CONFIG[inst.state] || STATE_MOTION_CONFIG.idle;
        const idleMode = updateIdleMoment(inst, now);
        currentIdleMode = idleMode;
        const tSec = now * 0.001;

        const baseGaze = computeStateGaze(inst, cfg, now, tSec);
        targetGx = baseGaze.x;
        targetGy = baseGaze.y;

        if (idleMode === 'look') {
          idleOverridesGaze = true;
          const elapsed = Math.max(0, now - inst.idleStartedAt);
          const stage = Math.floor((elapsed % 3600) / 900);
          if (stage === 0) {
            targetGx = -2.6;
            targetGy = 0;
          } else if (stage === 1) {
            targetGx = 2.6;
            targetGy = 0;
          } else if (stage === 2) {
            targetGx = 2.0;
            targetGy = -1.8;
          } else {
            targetGx = 0;
            targetGy = 0;
          }
        } else if (idleMode === 'peek') {
          idleOverridesGaze = true;
          targetGx = 2.8;
          targetGy = -0.5;
        } else if (idleMode === 'dream') {
          idleOverridesGaze = true;
          targetGx = 2.2;
          targetGy = -2.5;
        } else if (idleMode === 'wink') {
          leftSx = 1.18;
          leftSy = 0.1;
          rightSx = 1.0;
          rightSy = 1.05;
          suppressBlink = true;
        } else if (idleMode === 'sleepy') {
          idleOverridesGaze = true;
          leftSx = 1.04;
          leftSy = 0.28;
          rightSx = 1.04;
          rightSy = 0.28;
          targetGy = 1.4;
          suppressBlink = true;
        } else if (idleMode === 'shy') {
          idleOverridesGaze = true;
          leftSx = 1.15;
          leftSy = 0.12;
          rightSx = 1.15;
          rightSy = 0.12;
          suppressBlink = true;
        } else if (idleMode === 'stretch') {
          leftSx = 1.18;
          leftSy = 0.16;
          rightSx = 1.18;
          rightSy = 0.16;
          suppressBlink = true;
        } else if (idleMode === 'spark') {
          idleOverridesGaze = true;
          leftSx = 1.12;
          leftSy = 1.12;
          rightSx = 1.12;
          rightSy = 1.12;
          targetGy = -1.8;
          suppressBlink = true;
        } else if (idleMode === 'hum') {
          leftSx = 1.05;
          leftSy = 0.74;
          rightSx = 1.05;
          rightSy = 0.74;
        }

        if (!idleOverridesGaze && useFocusGaze && cfg.trackWeight > 0) {
          const fg = computeFocusGaze(inst);
          if (fg) {
            const focusWeight = Math.max(cfg.trackWeight, 0.85);
            targetGx = lerp(targetGx, fg.x * 3.0, focusWeight);
            targetGy = lerp(targetGy, fg.y * 3.0, focusWeight);
          }
        } else if (!idleOverridesGaze && pointerActive && gazeEnabled && inst.gaze && cfg.trackWeight > 0) {
          const ptr = computePointerGaze(inst);
          if (ptr) {
            const ptrX = ptr.x * 3.0;
            const ptrY = ptr.y * 3.0;
            targetGx = lerp(targetGx, ptrX, cfg.trackWeight);
            targetGy = lerp(targetGy, ptrY, cfg.trackWeight);
          }
        } else if (!idleOverridesGaze && trackedOrbit) {
          const orbGaze = computeOrbitEyeGaze(inst, trackedOrbit);
          if (orbGaze) {
            targetGx = orbGaze.x;
            targetGy = orbGaze.y;
          }
        }
      }

      if (petting) {
        leftSx = Math.max(leftSx, 1.14);
        leftSy = Math.min(leftSy, 0.22);
        rightSx = Math.max(rightSx, 1.14);
        rightSy = Math.min(rightSy, 0.22);
        suppressBlink = true;
      }

      const gazeSmooth = clamp(dt * 11, 0.08, 1);
      inst.gx = lerp(inst.gx, targetGx, gazeSmooth);
      inst.gy = lerp(inst.gy, targetGy, gazeSmooth);

      const blinkSy = suppressBlink ? 1 : computeBlinkScale(inst, now);
      const blinkSx = blinkSy < 0.99 ? 1 + (1 - blinkSy) * 0.14 : 1;

      const poking = now < inst.pokeUntil;
      const startling = now < inst.startleUntil;
      const celebrating = now < inst.victoryUntil;
      let pokeBoost = 1;
      let mouthTarget = 1;
      if (poking) {
        const remain = clamp((inst.pokeUntil - now) / 440, 0, 1);
        pokeBoost = 1 + 0.18 * remain;
        mouthTarget = 1 + 0.16 * remain;
      } else if (startling) {
        const remain = clamp((inst.startleUntil - now) / 280, 0, 1);
        pokeBoost = 1 + 0.12 * remain;
        mouthTarget = 1 + 0.1 * remain;
      } else if (celebrating) {
        const remain = clamp((inst.victoryUntil - now) / 340, 0, 1);
        pokeBoost = 1 + 0.08 * remain;
        mouthTarget = 1 + 0.12 * remain;
      }

      const targetLeftSx = leftSx * blinkSx * (leftSy > 0.4 ? pokeBoost : 1);
      const targetLeftSy = leftSy * blinkSy * (leftSy > 0.4 ? pokeBoost : 1);
      const targetRightSx = rightSx * blinkSx * (rightSy > 0.4 ? pokeBoost : 1);
      const targetRightSy = rightSy * blinkSy * (rightSy > 0.4 ? pokeBoost : 1);

      const waking = now < inst.wakeUntil;
      const scaleSmooth = waking
        ? clamp(dt * 7.2, 0.08, 0.35)
        : blinkSy < 0.99 || poking
          ? 1
          : clamp(dt * 12, 0.15, 1);
      inst.eyeScaleLeft.sx = lerp(inst.eyeScaleLeft.sx, targetLeftSx, scaleSmooth);
      inst.eyeScaleLeft.sy = lerp(inst.eyeScaleLeft.sy, targetLeftSy, scaleSmooth);
      inst.eyeScaleRight.sx = lerp(inst.eyeScaleRight.sx, targetRightSx, scaleSmooth);
      inst.eyeScaleRight.sy = lerp(inst.eyeScaleRight.sy, targetRightSy, scaleSmooth);

      for (let i = 0; i < inst.eyes.length; i += 1) {
        const eye = inst.eyes[i];
        const range = eye.gazeRange;
        let egx = 0;
        let egy = 0;
        if (range > 0) {
          const scaleFactor = range / 3.0;
          egx = clamp(inst.gx * scaleFactor, -range, range);
          egy = clamp(inst.gy * scaleFactor, -range, range);
        }
        const pair = eye.isLeft ? inst.eyeScaleLeft : inst.eyeScaleRight;
        const sx = eye.blinkable ? clamp(pair.sx, 0.7, 1.35) : poking ? clamp(pokeBoost, 1, 1.18) : 1;
        const sy = eye.blinkable ? clamp(pair.sy, 0.08, 1.35) : poking ? clamp(pokeBoost, 1, 1.18) : 1;
        const isIdentity =
          Math.abs(egx) < 0.005 &&
          Math.abs(egy) < 0.005 &&
          Math.abs(sx - 1) < 0.005 &&
          Math.abs(sy - 1) < 0.005;
        if (isIdentity) {
          removeAttr(eye.el, 'transform');
        } else {
          setAttr(eye.el, 'transform', buildEyeTransform(eye.cx, eye.cy, egx, egy, sx, sy));
        }
      }

      inst.mouthScale = lerp(inst.mouthScale, mouthTarget, clamp(dt * 16, 0.25, 1));
      if (inst.mouthEl) {
        if (Math.abs(inst.mouthScale - 1) < 0.004) {
          inst.mouthScale = 1;
          removeAttr(inst.mouthEl, 'transform');
        } else {
          setAttr(inst.mouthEl, 'transform', buildMouthTransform(inst.mouthCy, clamp(inst.mouthScale, 0.85, 1.22)));
        }
      }

      stepSpring(inst, now, dt, currentIdleMode);
    }

    function step(nowMs) {
      if (destroyed) return;
      const now = finiteOr(nowMs, nowFallback());
      if (pointer.stampPending) {
        pointer.lastMoveAt = now;
        pointer.stampPending = false;
      }
      if (focus.pendingDurationMs > 0) {
        focus.setAt = now;
        focus.until = now + focus.pendingDurationMs;
        focus.pendingDurationMs = 0;
      }
      const dt = lastStepAt === null ? 0.016 : clamp((now - lastStepAt) * 0.001, 0, 0.05);
      lastStepAt = now;
      if (!enabled) return;
      const pointerActive = pointer.active && now - pointer.lastMoveAt <= 4500;
      const focusActive = focus.active && now <= focus.until;
      if (focus.active && !focusActive) {
        focus.active = false;
        focus.excludeSvg = null;
      }
      const reduced = isReducedMotion();
      instances.forEach(function (inst) {
        if (inst.svgEl && inst.svgEl.isConnected === false) {
          instances.delete(inst.svgEl);
          return;
        }
        stepInstance(inst, now, dt, pointerActive, focusActive, reduced);
      });
      if (instances.size === 0) {
        stopLoop();
      }
    }

    function setPointer(x, y) {
      if (!Number.isFinite(x) || !Number.isFinite(y)) return;
      pointer.active = true;
      pointer.x = x;
      pointer.y = y;
      pointer.stampPending = true;
    }

    function clearPointer() {
      pointer.active = false;
      pointer.stampPending = false;
      pointer.lastMoveAt = -Infinity;
    }

    function setFocusPoint(x, y, durationMs, excludeSvg) {
      if (!Number.isFinite(x) || !Number.isFinite(y)) return false;
      const dur = clamp(finiteOr(Number(durationMs), 2200), 200, 12000);
      focus.active = true;
      focus.x = x;
      focus.y = y;
      focus.excludeSvg = excludeSvg || null;
      if (lastStepAt !== null) {
        focus.setAt = lastStepAt;
        focus.until = lastStepAt + dur;
        focus.pendingDurationMs = 0;
      } else {
        focus.pendingDurationMs = dur;
        focus.until = Infinity;
      }
      return true;
    }

    function clearFocusPoint() {
      focus.active = false;
      focus.setAt = -Infinity;
      focus.until = -Infinity;
      focus.excludeSvg = null;
      focus.pendingDurationMs = 0;
    }

    function setState(svgEl, state) {
      const inst = instances.get(svgEl);
      if (!inst) return;
      const prevState = inst.state;
      const prevExpr = inst.expression;
      const nextState = String(state || 'idle');
      inst.state = nextState;
      inst.expression = String(getAttr(svgEl, 'data-expression') || nextState);
      setAttr(svgEl, 'data-thyca-state', nextState);
      if (nextState !== 'idle' && inst.activeIdleMode !== null) {
        inst.activeIdleMode = null;
        applyIdleAttr(svgEl, null);
      }
      const now = lastStepAt !== null ? lastStepAt : nowFallback();
      if (prevState !== nextState) {
        applyTransitionBeat(inst, now, prevState, prevExpr, nextState, inst.expression, 'auto');
      }
      notifyStatus(inst);
    }

    function refreshExpression(svgEl, instOpts) {
      if (!svgEl || destroyed) return null;
      const inst = instances.get(svgEl);
      if (!inst) {
        return register(svgEl, instOpts);
      }
      const cfgOpts = instOpts || {};
      const now = lastStepAt !== null ? lastStepAt : nowFallback();
      const prevState = inst.state;
      const prevExpr = inst.expression;
      const exprAttr = String(getAttr(svgEl, 'data-expression') || '');
      const signatureMode = cfgOpts.signatureMode === true || exprAttr.indexOf('/') !== -1;
      const existingState = getAttr(svgEl, 'data-thyca-state');
      const nextState = signatureMode
        ? 'idle'
        : String(cfgOpts.state || existingState || inst.state || 'idle');

      const existingByEl = new Map();
      for (let i = 0; i < inst.orbits.length; i += 1) {
        existingByEl.set(inst.orbits[i].el, inst.orbits[i]);
      }

      const parsed = queryInstanceNodes(svgEl, signatureMode);
      const mergedOrbits = parsed.orbits.map(function (rec) {
        if (existingByEl.has(rec.el)) {
          return existingByEl.get(rec.el);
        }
        rec.originAt = now;
        return rec;
      });

      inst.state = nextState;
      inst.expression = exprAttr || nextState;
      inst.signatureMode = signatureMode;
      if (!signatureMode) {
        inst.rareActive = false;
      }
      inst.autoIdle = signatureMode ? false : cfgOpts.autoIdle !== undefined ? Boolean(cfgOpts.autoIdle) : inst.autoIdle;
      if (cfgOpts.gaze !== undefined) {
        inst.gaze = Boolean(cfgOpts.gaze);
      }
      if (cfgOpts.container && cfgOpts.container.style) {
        inst.container = cfgOpts.container;
      }
      inst.orientationDeg = parsed.orientationDeg;
      inst.eyes = parsed.eyes;
      inst.mouthEl = parsed.mouthEl;
      inst.mouthCy = parsed.mouthCy;
      inst.backLayer = parsed.backLayer;
      inst.orbits = mergedOrbits;
      inst.hasCompanionMoon = parsed.hasCompanionMoon;

      setAttr(svgEl, 'data-motion', enabled ? 'on' : 'off');
      if (signatureMode) {
        removeAttr(svgEl, 'data-thyca-state');
        if (inst.activeIdleMode !== null) {
          inst.activeIdleMode = null;
          applyIdleAttr(svgEl, null);
        }
      } else {
        setAttr(svgEl, 'data-thyca-state', nextState);
        if (nextState !== 'idle' && inst.activeIdleMode !== null) {
          inst.activeIdleMode = null;
          applyIdleAttr(svgEl, null);
        }
        if (cfgOpts.idleMode && cfgOpts.idleMode !== 'auto') {
          setIdleMode(svgEl, cfgOpts.idleMode);
        }
      }

      applyTransitionBeat(
        inst,
        now,
        prevState,
        prevExpr,
        nextState,
        inst.expression,
        cfgOpts.transition || 'auto'
      );
      notifyStatus(inst);
      return inst;
    }

    function setIdleMode(svgEl, mode) {
      const inst = instances.get(svgEl);
      if (!inst) return;
      if (inst.signatureMode) {
        inst.lockedIdleMode = null;
        inst.activeIdleMode = null;
        applyIdleAttr(svgEl, null);
        notifyStatus(inst);
        return;
      }
      const now = lastStepAt !== null ? lastStepAt : nowFallback();
      if (!mode || mode === 'auto') {
        inst.lockedIdleMode = null;
        inst.activeIdleMode = null;
        inst.nextIdleAt = now + randRange(6500, 12500);
        applyIdleAttr(svgEl, null);
        notifyStatus(inst);
        return;
      }
      const key = String(mode);
      if (IDLE_MODES.indexOf(key) === -1) return;
      inst.lockedIdleMode = key;
      inst.activeIdleMode = inst.state === 'idle' ? key : null;
      if (lastStepAt !== null) {
        inst.idleStartedAt = lastStepAt;
        inst.idleStartPending = false;
      } else {
        inst.idleStartedAt = 0;
        inst.idleStartPending = true;
      }
      applyIdleAttr(svgEl, inst.activeIdleMode);
      notifyStatus(inst);
    }

    function pet(svgEl, durationMs) {
      const inst = instances.get(svgEl);
      if (!inst || !enabled) return false;
      const dur = clamp(finiteOr(Number(durationMs), 1600), 400, 5000);
      inst.spring.vsy -= 1.25;
      inst.spring.vy += 3.6;
      inst.spring.vtilt += (Math.random() < 0.5 ? -1 : 1) * 14;
      inst.petDurationMs = dur;
      if (lastStepAt !== null) {
        inst.petPending = false;
        inst.petStartedAt = lastStepAt;
        inst.petUntil = lastStepAt + dur;
      } else {
        inst.petPending = true;
      }
      inst.petAttrOn = true;
      setAttr(svgEl, 'data-pet', 'on');
      if (onPet) {
        onPet(svgEl, inst.planetId, dur);
      }
      notifyStatus(inst);
      return true;
    }

    function poke(svgEl) {
      const inst = instances.get(svgEl);
      if (!inst || !enabled) return null;
      const now = lastStepAt !== null ? lastStepAt : nowFallback();
      if (now - inst.lastPokeAt <= 2400) {
        inst.pokeStreak += 1;
      } else {
        inst.pokeStreak = 1;
      }
      inst.lastPokeAt = now;
      const combo = inst.pokeStreak;
      const mood = combo >= 5 ? 'dizzy' : combo >= 3 ? 'teased' : 'happy';
      if (combo >= 5) {
        inst.pokeStreak = 0;
        inst.spring.vx += (Math.random() < 0.5 ? -1 : 1) * 32;
        inst.spring.vsy -= 4.2;
        inst.spring.vtilt += (Math.random() < 0.5 ? -1 : 1) * 95;
      } else if (combo >= 3) {
        inst.spring.vsy -= 5.5;
        inst.spring.vy += 14;
        inst.spring.vtilt += (Math.random() < 0.5 ? -1 : 1) * 72;
      } else {
        inst.spring.vsy -= 4.6;
        inst.spring.vy += 12;
        inst.spring.vtilt += (Math.random() < 0.5 ? -1 : 1) * 55;
      }
      if (lastStepAt !== null) {
        inst.pokePending = false;
        inst.pokeStartedAt = lastStepAt;
        inst.pokeUntil = lastStepAt + 440;
        inst.nextBlinkAt = lastStepAt + randRange(2400, 5400);
      } else {
        inst.pokePending = true;
      }
      inst.blinkPhase = 'idle';
      inst.pendingDoubleBlink = false;
      if (onPokeCombo) {
        onPokeCombo(svgEl, inst.planetId, combo, mood);
      }
      notifyStatus(inst);
      return { combo: combo, mood: mood };
    }

    function setEnabled(flag) {
      enabled = Boolean(flag);
      instances.forEach(function (inst) {
        setAttr(inst.svgEl, 'data-motion', enabled ? 'on' : 'off');
        if (!enabled) {
          applyIdleAttr(inst.svgEl, null);
          if (inst.petAttrOn) {
            inst.petAttrOn = false;
            removeAttr(inst.svgEl, 'data-pet');
          }
          resetDomTransforms(inst);
        } else if (!inst.signatureMode && inst.state === 'idle' && inst.lockedIdleMode) {
          inst.activeIdleMode = inst.lockedIdleMode;
          applyIdleAttr(inst.svgEl, inst.activeIdleMode);
        }
        notifyStatus(inst);
      });
      if (enabled) {
        scheduleLoop();
      } else {
        stopLoop();
      }
    }

    function setGazeEnabled(flag) {
      gazeEnabled = Boolean(flag);
      instances.forEach(function (inst) {
        notifyStatus(inst);
      });
    }

    function findOrbitRecord(inst, idOrIndex) {
      if (!inst || !inst.orbits || inst.orbits.length === 0) return null;
      if (typeof idOrIndex === 'number') {
        return inst.orbits[idOrIndex] || null;
      }
      const key = String(idOrIndex);
      for (let i = 0; i < inst.orbits.length; i += 1) {
        if (inst.orbits[i].id === key) return inst.orbits[i];
      }
      const asNum = Number(key);
      if (Number.isInteger(asNum) && inst.orbits[asNum]) {
        return inst.orbits[asNum];
      }
      return null;
    }

    function getOrbits(svgEl) {
      const inst = instances.get(svgEl);
      if (!inst || !inst.orbits) return [];
      return inst.orbits.map(function (o, idx) {
        const snap = cloneOrbitSpec(o);
        snap.index = idx;
        return snap;
      });
    }

    function setOrbitParams(svgEl, idOrIndex, partialSpec) {
      const inst = instances.get(svgEl);
      const o = findOrbitRecord(inst, idOrIndex);
      if (!o || !partialSpec || typeof partialSpec !== 'object') return null;
      const merged = cloneOrbitSpec(o);
      if (Object.prototype.hasOwnProperty.call(partialSpec, 'radius') || Object.prototype.hasOwnProperty.call(partialSpec, 'rx')) {
        if (!Object.prototype.hasOwnProperty.call(partialSpec, 'ry')) {
          delete merged.ry;
        }
      }
      if (Object.prototype.hasOwnProperty.call(partialSpec, 'inclinationDeg') && !Object.prototype.hasOwnProperty.call(partialSpec, 'ry')) {
        delete merged.ry;
      }
      if (Object.prototype.hasOwnProperty.call(partialSpec, 'ry') && !Object.prototype.hasOwnProperty.call(partialSpec, 'inclinationDeg')) {
        delete merged.inclinationDeg;
      }
      if (Object.prototype.hasOwnProperty.call(partialSpec, 'phaseDeg') && !Object.prototype.hasOwnProperty.call(partialSpec, 'phase')) {
        delete merged.phase;
      }
      if (Object.prototype.hasOwnProperty.call(partialSpec, 'phase') && !Object.prototype.hasOwnProperty.call(partialSpec, 'phaseDeg')) {
        delete merged.phaseDeg;
      }
      if (Object.prototype.hasOwnProperty.call(partialSpec, 'speed') && !Object.prototype.hasOwnProperty.call(partialSpec, 'direction')) {
        delete merged.direction;
      }
      Object.assign(merged, partialSpec);
      const nextSpec = orbits.normalizeOrbitSpec(merged);
      if (!nextSpec.id) {
        nextSpec.id = o.id;
      }
      applyOrbitSpecToRecord(o, nextSpec);
      orbits.writeOrbitSpecToElement(o.el, nextSpec);
      const now = lastStepAt !== null ? lastStepAt : nowFallback();
      const origin = Number.isFinite(o.originAt) ? o.originAt : inst.orbitOriginAt;
      const elapsed = enabled ? Math.max(0, (now - origin) * 0.001) : 0;
      applySingleOrbitSample(inst, o, elapsed);
      notifyStatus(inst);
      return cloneOrbitSpec(o);
    }

    function resetOrbits(svgEl) {
      const inst = instances.get(svgEl);
      if (!inst || !inst.orbits) return [];
      const now = lastStepAt !== null ? lastStepAt : nowFallback();
      const elapsed = enabled ? Math.max(0, (now - inst.orbitOriginAt) * 0.001) : 0;
      for (let i = 0; i < inst.orbits.length; i += 1) {
        const o = inst.orbits[i];
        applyOrbitSpecToRecord(o, o.initialSpec);
        orbits.writeOrbitSpecToElement(o.el, o.initialSpec);
        const origin = Number.isFinite(o.originAt) ? o.originAt : inst.orbitOriginAt;
        const elapsed = enabled ? Math.max(0, (now - origin) * 0.001) : 0;
        applySingleOrbitSample(inst, o, elapsed);
      }
      notifyStatus(inst);
      return getOrbits(svgEl);
    }

    function getInstanceState(svgEl) {
      const inst = instances.get(svgEl);
      if (!inst) return null;
      const now = lastStepAt !== null ? lastStepAt : nowFallback();
      return {
        planetId: inst.planetId || null,
        state: inst.state,
        signatureMode: inst.signatureMode,
        activeIdleMode: inst.activeIdleMode,
        lockedIdleMode: inst.lockedIdleMode,
        blinkPhase: inst.blinkPhase,
        gx: inst.gx,
        gy: inst.gy,
        poking: Boolean(inst.pokePending) || now < inst.pokeUntil,
        petting: Boolean(inst.petPending) || now < inst.petUntil,
        pokeStreak: inst.pokeStreak,
        waking: now < inst.wakeUntil,
        startling: now < inst.startleUntil,
        celebrating: now < inst.victoryUntil,
        rareActive: Boolean(inst.rareActive),
        eyeScaleY: inst.eyeScaleLeft.sy,
        orbitOriginAt: inst.orbitOriginAt,
        enabled: enabled,
        gazeEnabled: gazeEnabled,
        moonMood: inst.moonMood || null,
        bodyPose: {
          tx: inst.bodyPose.tx,
          ty: inst.bodyPose.ty,
          rot: inst.bodyPose.rot,
          sx: inst.bodyPose.sx,
          sy: inst.bodyPose.sy,
        },
        orbits: inst.orbits.map(function (o) {
          return {
            id: o.id,
            inFront: o.inFront,
            px: o.px,
            py: o.py,
            z: o.z,
            scale: o.scale,
            parentId: o.parentId,
          };
        }),
        spring: {
          x: inst.spring.x,
          y: inst.spring.y,
          scaleY: inst.spring.scaleY,
          tilt: inst.spring.tilt,
        },
      };
    }

    function register(svgEl, instOpts) {
      if (!svgEl || destroyed) return null;
      if (instances.has(svgEl)) {
        unregister(svgEl);
      }
      const cfgOpts = instOpts || {};
      const now = lastStepAt !== null ? lastStepAt : nowFallback();
      const exprAttr = String(getAttr(svgEl, 'data-expression') || '');
      const signatureMode = cfgOpts.signatureMode === true || exprAttr.indexOf('/') !== -1;
      const parsed = queryInstanceNodes(svgEl, signatureMode);
      const existingState = getAttr(svgEl, 'data-thyca-state');
      const state = String(cfgOpts.state || existingState || 'idle');
      const phaseOffset = Number.isFinite(cfgOpts.phaseOffset)
        ? cfgOpts.phaseOffset
        : ((seq * 0.73) % 4.4);
      seq += 1;

      const rawParent = cfgOpts.container || svgEl.parentElement || svgEl.parentNode || null;
      const container = rawParent && rawParent.style ? rawParent : null;

      if (svgEl.style && typeof svgEl.style.setProperty === 'function') {
        svgEl.style.setProperty('--solar-phase', '-' + fmt(phaseOffset) + 's');
      }
      setAttr(svgEl, 'data-motion', enabled ? 'on' : 'off');
      if (cfgOpts.state || (!signatureMode && !hasAttr(svgEl, 'data-thyca-state'))) {
        setAttr(svgEl, 'data-thyca-state', state);
      }
      if (signatureMode) {
        applyIdleAttr(svgEl, null);
      }

      const planetId = detectPlanetId(svgEl, cfgOpts.planetId);
      const blinkMult = getPersonality(planetId).blinkScale || 1;
      const inst = {
        svgEl: svgEl,
        planetId: planetId,
        container: container,
        state: state,
        expression: exprAttr || state,
        signatureMode: signatureMode,
        autoIdle: signatureMode ? false : Boolean(cfgOpts.autoIdle),
        gaze: cfgOpts.gaze !== undefined ? Boolean(cfgOpts.gaze) : true,
        orientationDeg: parsed.orientationDeg,
        eyes: parsed.eyes,
        mouthEl: parsed.mouthEl,
        mouthCy: parsed.mouthCy,
        backLayer: parsed.backLayer,
        orbits: parsed.orbits,
        hasCompanionMoon: parsed.hasCompanionMoon,
        moonMood: null,
        orbitOriginAt: now,
        phaseOffset: phaseOffset,
        timersSeeded: lastStepAt !== null,
        idleStartPending: false,
        pokePending: false,
        petPending: false,
        petAttrOn: false,
        petStartedAt: 0,
        petUntil: 0,
        petDurationMs: 1600,
        pokeStreak: 0,
        lastPokeAt: -Infinity,
        nextBlinkAt: now + randRange(1200, 4600) * blinkMult,
        blinkPhase: 'idle',
        blinkPhaseStart: 0,
        pendingDoubleBlink: false,
        gx: 0,
        gy: 0,
        wanderTargetX: 0,
        wanderTargetY: 0,
        nextWanderAt: now + randRange(1200, 3200),
        groupTargetX: 0,
        groupTargetY: 0,
        nextGroupGlanceAt: now + randRange(900, 2200),
        lockedIdleMode: null,
        activeIdleMode: null,
        lastIdleMode: null,
        idleStartedAt: 0,
        idleEndsAt: 0,
        nextIdleAt: now + randRange(6500, 12500),
        rareActive: false,
        nextRareIdleAt: now + randRange(10000, 18000),
        pokeStartedAt: 0,
        pokeUntil: 0,
        wakeUntil: 0,
        startleUntil: 0,
        victoryUntil: 0,
        eyeScaleLeft: { sx: 1, sy: 1 },
        eyeScaleRight: { sx: 1, sy: 1 },
        mouthScale: 1,
        bodyPose: { tx: 0, ty: 0, rot: 0, sx: 1, sy: 1 },
        spring: {
          x: 0,
          y: 0,
          scaleY: 1,
          tilt: 0,
          vx: 0,
          vy: 0,
          vsy: 0,
          vtilt: 0,
        },
      };

      instances.set(svgEl, inst);
      if (!signatureMode && cfgOpts.idleMode && cfgOpts.idleMode !== 'auto') {
        setIdleMode(svgEl, cfgOpts.idleMode);
      }
      scheduleLoop();
      return inst;
    }

    function unregister(svgEl) {
      const inst = instances.get(svgEl);
      if (!inst) return;
      applyIdleAttr(svgEl, null);
      removeAttr(svgEl, 'data-motion');
      removeAttr(svgEl, 'data-pet');
      if (inst.hasCompanionMoon && !getAttr(svgEl, 'data-moon-mood-lock')) {
        removeAttr(svgEl, 'data-moon-mood');
      }
      resetDomTransforms(inst);
      instances.delete(svgEl);
      if (instances.size === 0) {
        stopLoop();
      }
    }

    function clear() {
      const keys = Array.from(instances.keys());
      for (let i = 0; i < keys.length; i += 1) {
        unregister(keys[i]);
      }
    }

    function destroy() {
      clear();
      stopLoop();
      clearPointer();
      clearFocusPoint();
      destroyed = true;
    }

    function setRareSignatureIdle(flag) {
      rareSignatureIdle = Boolean(flag);
    }

    function triggerRareIdle(svgEl) {
      const inst = instances.get(svgEl);
      if (!inst || !onRareIdle || !inst.planetId || inst.rareActive) return false;
      const now = lastStepAt !== null ? lastStepAt : nowFallback();
      inst.rareActive = true;
      inst.nextRareIdleAt = now + 26000;
      onRareIdle(inst.svgEl, inst.planetId, rareIdleDurationMs);
      return true;
    }

    function clearRareIdle(svgEl) {
      const inst = instances.get(svgEl);
      if (!inst) return;
      inst.rareActive = false;
    }

    return {
      step: step,
      setPointer: setPointer,
      clearPointer: clearPointer,
      setFocusPoint: setFocusPoint,
      clearFocusPoint: clearFocusPoint,
      setState: setState,
      refreshExpression: refreshExpression,
      setIdleMode: setIdleMode,
      pet: pet,
      poke: poke,
      setEnabled: setEnabled,
      setGazeEnabled: setGazeEnabled,
      setRareSignatureIdle: setRareSignatureIdle,
      triggerRareIdle: triggerRareIdle,
      clearRareIdle: clearRareIdle,
      getOrbits: getOrbits,
      setOrbitParams: setOrbitParams,
      resetOrbits: resetOrbits,
      getInstanceState: getInstanceState,
      register: register,
      unregister: unregister,
      clear: clear,
      destroy: destroy,
    };
  }

  return {
    THYCA_STATES: THYCA_STATES,
    IDLE_MODES: IDLE_MODES,
    IDLE_CATALOG: IDLE_CATALOG,
    STATE_MOTION_CONFIG: STATE_MOTION_CONFIG,
    PLANET_PERSONALITIES: PLANET_PERSONALITIES,
    createController: createController,
  };
});

(function (root, factory) {
  'use strict';
  const api = factory();
  if (typeof module === 'object' && module.exports) {
    module.exports = api;
  }
  if (root) {
    root.SolarInteractions = api;
  }
})(typeof globalThis !== 'undefined' ? globalThis : this, function () {
  'use strict';

  const PROJECTILE_SVGS = {
    comet:
      '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 96 56" width="76" height="44">' +
      '<path fill="#60B6FF" fill-opacity="0.65" stroke="none" d="M 60 28 L 4 12 L 24 24 L 2 30 L 26 34 L 8 46 Z"/>' +
      '<path fill="#BAE6FD" fill-opacity="0.82" stroke="none" d="M 62 28 L 16 18 L 30 27 L 14 34 L 32 36 Z"/>' +
      '<path fill="none" stroke="#2B9DFF" stroke-width="2.0" stroke-linecap="round" d="M 52 21 L 14 14 M 50 35 L 18 42"/>' +
      '<path fill="#F0F4F7" stroke="#231F1D" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round" d="M 62 17 C 66 15.8, 72 15.8, 75 17 L 79 13.5 L 80 18.5 A 12 12 0 1 1 58 20 L 58 14.5 L 62 17 Z"/>' +
      '<circle cx="74" cy="26" r="1.7" fill="#231F1D" stroke="none"/>' +
      '<circle cx="66" cy="26" r="1.7" fill="#231F1D" stroke="none"/>' +
      '<path fill="none" stroke="#231F1D" stroke-width="1.8" stroke-linecap="round" d="M 68 30 Q 70.5 33, 73 30"/>' +
      '</svg>',
    'solar-wave':
      '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 72 72" width="58" height="58">' +
      '<path fill="none" stroke="#FF9F2E" stroke-opacity="0.52" stroke-width="7.5" stroke-linecap="round" d="M 22 10 Q 56 36, 22 62"/>' +
      '<path fill="none" stroke="#FDE047" stroke-width="3.2" stroke-linecap="round" d="M 28 14 Q 58 36, 28 58"/>' +
      '<path fill="none" stroke="#EA580C" stroke-width="2.2" stroke-linecap="round" d="M 16 20 Q 42 36, 16 52"/>' +
      '</svg>',
    'ice-crystal':
      '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 40 40" width="28" height="28">' +
      '<path fill="#E0F7FF" stroke="#231F1D" stroke-width="2.1" stroke-linejoin="round" d="M 20 4 L 33 17 L 20 36 L 7 17 Z"/>' +
      '<path fill="#7DD3FC" stroke="none" d="M 20 4 L 33 17 L 20 36 Z"/>' +
      '<path fill="none" stroke="#231F1D" stroke-width="2.1" stroke-linejoin="round" d="M 20 4 L 33 17 L 20 36 L 7 17 Z"/>' +
      '</svg>',
    'stink-cloud':
      '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 48" width="52" height="39">' +
      '<path fill="#A3D966" stroke="#231F1D" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" d="M 16 36 C 9 36, 6 29, 10 24 C 8 17, 15 12, 22 15 C 26 9, 37 9, 41 15 C 49 13, 55 20, 52 27 C 56 33, 50 39, 43 37 C 37 42, 26 42, 21 37 Z"/>' +
      '<path fill="none" stroke="#4D7C0F" stroke-width="1.8" stroke-linecap="round" d="M 24 22 C 27 19, 33 20, 32 24 C 31 27, 26 27, 26 24"/>' +
      '<path fill="none" stroke="#3F6212" stroke-width="1.8" stroke-linecap="round" d="M 42 8 Q 44 4, 42 2 M 48 11 Q 50 7, 48 5"/>' +
      '</svg>',
    diamond:
      '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 44 44" width="32" height="32">' +
      '<path fill="#BAE6FD" stroke="#231F1D" stroke-width="2.1" stroke-linejoin="round" d="M 12 8 L 32 8 L 39 18 L 22 38 L 5 18 Z"/>' +
      '<path fill="#E0FDFF" stroke="none" d="M 12 8 L 32 8 L 28 18 L 16 18 Z"/>' +
      '<path fill="none" stroke="#0284C7" stroke-width="1.4" stroke-linecap="round" d="M 5 18 L 39 18 M 16 18 L 22 38 L 28 18"/>' +
      '<path fill="none" stroke="#231F1D" stroke-width="2.1" stroke-linejoin="round" d="M 12 8 L 32 8 L 39 18 L 22 38 L 5 18 Z"/>' +
      '</svg>',
    'wind-gust':
      '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 76 44" width="62" height="36">' +
      '<path fill="none" stroke="#67E8F9" stroke-width="4.2" stroke-linecap="round" d="M 6 14 Q 36 8, 62 14 C 70 16, 68 24, 60 22"/>' +
      '<path fill="none" stroke="#0EA5E9" stroke-width="2.6" stroke-linecap="round" d="M 12 26 Q 42 24, 68 28"/>' +
      '<path fill="none" stroke="#BAE6FD" stroke-width="2.4" stroke-linecap="round" d="M 18 36 Q 40 34, 56 38"/>' +
      '</svg>',
    'heat-wave':
      '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 48" width="50" height="38">' +
      '<path fill="none" stroke="#FB923C" stroke-width="3.6" stroke-linecap="round" d="M 10 14 Q 20 8, 30 14 T 50 14"/>' +
      '<path fill="none" stroke="#FACC15" stroke-width="3.2" stroke-linecap="round" d="M 14 25 Q 24 19, 34 25 T 54 25"/>' +
      '<path fill="none" stroke="#F97316" stroke-width="2.8" stroke-linecap="round" d="M 10 36 Q 20 30, 30 36 T 50 36"/>' +
      '</svg>',
    'dust-gust':
      '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 68 44" width="54" height="36">' +
      '<path fill="none" stroke="#F7A866" stroke-width="4.4" stroke-linecap="round" d="M 8 24 C 22 12, 42 12, 58 20 C 64 23, 60 32, 50 30"/>' +
      '<path fill="none" stroke="#EA580C" stroke-width="2.0" stroke-linecap="round" d="M 14 31 C 28 24, 42 26, 54 34"/>' +
      '<circle cx="24" cy="14" r="2.2" fill="#D97A4A" stroke="#231F1D" stroke-width="1.2"/>' +
      '<circle cx="48" cy="12" r="1.9" fill="#FAD49B" stroke="#231F1D" stroke-width="1.2"/>' +
      '</svg>',
    'speed-bolt':
      '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 84 36" width="68" height="29">' +
      '<path fill="none" stroke="#FF9F2E" stroke-opacity="0.72" stroke-width="5.2" stroke-linecap="round" d="M 6 18 L 66 18"/>' +
      '<path fill="none" stroke="#FFE066" stroke-width="2.6" stroke-linecap="round" d="M 16 11 L 58 11 M 22 25 L 60 25"/>' +
      '<circle cx="70" cy="18" r="6.2" fill="#FFF6C7" stroke="#EA580C" stroke-width="2.2"/>' +
      '</svg>',
    'radio-ping':
      '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 56 56" width="44" height="44">' +
      '<circle cx="14" cy="28" r="4.2" fill="#38BDF8" stroke="#231F1D" stroke-width="2.0"/>' +
      '<path fill="none" stroke="#0284C7" stroke-width="2.6" stroke-linecap="round" d="M 24 18 A 14 14 0 0 1 24 38"/>' +
      '<path fill="none" stroke="#38BDF8" stroke-width="2.4" stroke-linecap="round" d="M 34 11 A 23 23 0 0 1 34 45"/>' +
      '</svg>',
    'radio-pong':
      '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 56 56" width="44" height="44">' +
      '<circle cx="14" cy="28" r="4.2" fill="#34D399" stroke="#231F1D" stroke-width="2.0"/>' +
      '<path fill="none" stroke="#059669" stroke-width="2.6" stroke-linecap="round" d="M 24 18 A 14 14 0 0 1 24 38"/>' +
      '<path fill="none" stroke="#34D399" stroke-width="2.4" stroke-linecap="round" d="M 34 11 A 23 23 0 0 1 34 45"/>' +
      '</svg>',
    heart:
      '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 48 44" width="36" height="33">' +
      '<path fill="#F497B6" stroke="#231F1D" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round" d="M 24 14 C 19 6, 7 8, 7 18 C 7 27, 17 34, 24 38 C 31 34, 41 27, 41 18 C 41 8, 29 6, 24 14 Z"/>' +
      '<path fill="#FBCFE8" stroke="none" d="M 14 15 C 12 17, 12 20, 14 22 C 15 19, 16 17, 18 15 Z"/>' +
      '</svg>',
    'mini-heart':
      '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 28 26" width="22" height="20">' +
      '<path fill="#F472B6" stroke="#231F1D" stroke-width="2.0" stroke-linecap="round" stroke-linejoin="round" d="M 14 8 C 11 3.5, 4 4.5, 4 10.5 C 4 16, 10 20, 14 22.5 C 18 20, 24 16, 24 10.5 C 24 4.5, 17 3.5, 14 8 Z"/>' +
      '<path fill="#FBCFE8" stroke="none" d="M 8.5 8.8 C 7.5 10, 7.5 11.6, 8.6 12.6 C 9.2 11.1, 9.8 9.9, 10.8 8.8 Z"/>' +
      '</svg>',
    burst:
      '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 96 96" width="84" height="84">' +
      '<path fill="#FDE047" stroke="#231F1D" stroke-width="2.6" stroke-linejoin="round" d="M 48 6 L 57 30 L 82 18 L 68 41 L 92 52 L 66 59 L 76 84 L 51 69 L 38 90 L 35 64 L 10 70 L 27 49 L 8 31 L 34 33 Z"/>' +
      '<path fill="#FB923C" stroke="none" d="M 48 22 L 54 37 L 70 30 L 60 45 L 74 52 L 58 56 L 63 70 L 49 60 L 40 72 L 39 57 L 24 60 L 35 48 L 24 37 L 40 39 Z"/>' +
      '</svg>',
    steam:
      '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 56" width="52" height="46">' +
      '<path fill="none" stroke="#9CA3AF" stroke-opacity="0.78" stroke-width="3.2" stroke-linecap="round" d="M 18 48 C 12 38, 22 30, 16 20 C 12 14, 18 8, 22 6"/>' +
      '<path fill="none" stroke="#D1D5DB" stroke-opacity="0.86" stroke-width="3.6" stroke-linecap="round" d="M 34 50 C 40 38, 28 28, 34 16 C 38 10, 34 5, 30 4"/>' +
      '<path fill="none" stroke="#9CA3AF" stroke-opacity="0.72" stroke-width="2.8" stroke-linecap="round" d="M 48 46 C 44 37, 52 29, 46 19"/>' +
      '</svg>',
    'phobos-crack':
      '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 88 64" width="78" height="56">' +
      '<path fill="#C4B5A5" stroke="#231F1D" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round" d="M 14 34 C 12 22, 22 14, 34 16 L 39 26 L 33 35 L 38 46 C 26 50, 16 44, 14 34 Z"/>' +
      '<path fill="#9E8E7E" stroke="none" d="M 16 36 C 20 43, 28 46, 36 45 L 32 36 C 25 38, 20 38, 16 36 Z"/>' +
      '<circle cx="24" cy="27" r="3.4" fill="#8C7B6B" stroke="none"/>' +
      '<path fill="#B8A898" stroke="#231F1D" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round" d="M 52 15 C 65 14, 75 23, 73 36 C 71 46, 61 50, 50 47 L 55 36 L 49 26 Z"/>' +
      '<path fill="#8F7E6E" stroke="none" d="M 51 45 C 60 48, 69 44, 71 36 C 65 40, 58 42, 51 45 Z"/>' +
      '<circle cx="62" cy="31" r="2.6" fill="#7D6C5C" stroke="none"/>' +
      '<path fill="none" stroke="#F97316" stroke-width="3.6" stroke-linecap="round" stroke-linejoin="round" d="M 44 10 L 47 22 L 41 32 L 46 42 L 43 54"/>' +
      '<path fill="none" stroke="#FDE047" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" d="M 44 10 L 47 22 L 41 32 L 46 42 L 43 54"/>' +
      '<path fill="#D97A4A" stroke="#231F1D" stroke-width="1.3" stroke-linejoin="round" d="M 39 10 L 42 7 L 44 11 Z"/>' +
      '<path fill="#C4B5A5" stroke="#231F1D" stroke-width="1.3" stroke-linejoin="round" d="M 47 52 L 52 50 L 50 56 Z"/>' +
      '<circle cx="34" cy="54" r="2.1" fill="#D97A4A" stroke="#231F1D" stroke-width="1.2"/>' +
      '<circle cx="56" cy="11" r="1.9" fill="#E39C6B" stroke="#231F1D" stroke-width="1.2"/>' +
      '</svg>',
  };

  const INTERACTION_CATALOG = {
    'sun/solar-flare': {
      id: 'sun/solar-flare',
      source: 'sun',
      targetMode: 'multi',
      weight: 1.2,
      labelVi: 'Bão Mặt Trời (CME)',
      tone: 'sun',
      sourceCallout: 'BÃO MẶT TRỜI!',
      sourceExpr: 'sun/flare',
      projectile: 'solar-wave',
      durationMs: 3600,
    },
    'jupiter/comet-throw': {
      id: 'jupiter/comet-throw',
      source: 'jupiter',
      targetMode: 'other',
      weight: 1.6,
      labelVi: 'Sao Mộc ném Sao Chổi',
      tone: 'hot',
      sourceCallout: 'NÉM NÈ!',
      sourceExpr: 'jupiter/slingshot',
      projectile: 'comet',
      durationMs: 4400,
    },
    'saturn/ice-shower': {
      id: 'saturn/ice-shower',
      source: 'saturn',
      targetMode: 'other',
      weight: 1.0,
      labelVi: 'Sao Thổ tung mưa băng',
      tone: 'cool',
      sourceCallout: 'TUNG BĂNG!',
      sourceExpr: 'saturn/icy-rings',
      projectile: 'ice-crystal',
      projectileCount: 3,
      targetExpr: 'hype',
      targetImpact: 'frozen',
      targetCallout: 'LẠNH QUÁ!',
      durationMs: 3000,
    },
    'uranus/stink-drift': {
      id: 'uranus/stink-drift',
      source: 'uranus',
      targetMode: 'other',
      weight: 1.1,
      labelVi: 'Thiên Vương xì khí H₂S',
      tone: 'stink',
      sourceCallout: 'PFFT...',
      sourceExpr: 'uranus/stink-puff',
      projectile: 'stink-cloud',
      targetExpr: 'angry',
      targetImpact: 'stink',
      targetCallout: 'ÚI MÙI GÌ?!',
      durationMs: 3300,
    },
    'neptune/supersonic-gust': {
      id: 'neptune/supersonic-gust',
      source: 'neptune',
      targetMode: 'other',
      weight: 0.85,
      labelVi: 'Hải Vương thổi gió siêu thanh',
      tone: 'cool',
      sourceCallout: 'VÙÙÙ!',
      sourceExpr: 'neptune/supersonic',
      projectile: 'wind-gust',
      targetExpr: 'hype',
      targetImpact: 'dizzy',
      targetCallout: 'BAY MẤT!!',
      durationMs: 2800,
    },
    'neptune/diamond-gift': {
      id: 'neptune/diamond-gift',
      source: 'neptune',
      targetMode: 'other',
      weight: 0.85,
      labelVi: 'Hải Vương rải mưa kim cương',
      tone: 'cool',
      sourceCallout: 'TẶNG KIM CƯƠNG!',
      sourceExpr: 'neptune/diamond-rain',
      projectile: 'diamond',
      projectileCount: 2,
      targetExpr: 'love',
      targetImpact: 'love',
      targetCallout: 'LẤP LÁNH!',
      durationMs: 3100,
    },
    'venus/sauna-wave': {
      id: 'venus/sauna-wave',
      source: 'venus',
      targetMode: 'other',
      weight: 0.9,
      labelVi: 'Sao Kim phả sóng nhiệt',
      tone: 'hot',
      sourceCallout: 'HƠI NÓNG!',
      sourceExpr: 'venus/sauna-diva',
      projectile: 'heat-wave',
      targetExpr: 'confused',
      targetImpact: 'warm',
      targetCallout: 'NÓNG BỪNG!',
      durationMs: 3000,
    },
    'mars/dust-gust': {
      id: 'mars/dust-gust',
      source: 'mars',
      targetMode: 'other',
      weight: 0.9,
      labelVi: 'Sao Hỏa thổi bão bụi',
      tone: 'sun',
      sourceCallout: 'BÃO BỤI!',
      sourceExpr: 'mars/dust-storm',
      projectile: 'dust-gust',
      targetExpr: 'hype',
      targetImpact: 'dizzy',
      targetCallout: 'HẮT XÌ!',
      durationMs: 2900,
    },
    'mars/phobos-ring': {
      id: 'mars/phobos-ring',
      source: 'mars',
      targetMode: 'other',
      weight: 1.15,
      labelVi: 'Sao Hỏa xé Phobos làm nhẫn (Roche)',
      tone: 'sun',
      sourceCallout: 'TA CŨNG MUỐN NHẪN!!',
      sourceExpr: 'alert',
      projectile: 'phobos-crack',
      durationMs: 8200,
    },
    'mercury/speed-flyby': {
      id: 'mercury/speed-flyby',
      source: 'mercury',
      targetMode: 'other',
      weight: 0.9,
      labelVi: 'Sao Thủy lao vèo siêu tốc',
      tone: 'sun',
      sourceCallout: 'VÈO!!',
      sourceExpr: 'mercury/speed-orbit',
      projectile: 'speed-bolt',
      targetExpr: 'confused',
      targetImpact: 'dizzy',
      targetCallout: 'CHÓNG MẶT!',
      durationMs: 2700,
    },
    'earth/satellite-ping': {
      id: 'earth/satellite-ping',
      source: 'earth',
      targetMode: 'other',
      weight: 0.9,
      labelVi: 'Trái Đất gửi PING — PONG',
      tone: 'cool',
      sourceCallout: 'PING!',
      sourceExpr: 'earth/satellite-swarm',
      projectile: 'radio-ping',
      targetExpr: 'alert',
      targetExprFollowup: 'happy',
      targetImpact: 'shielded',
      targetCallout: 'PONG!',
      returnProjectile: 'radio-ping',
      sourceReturnExpr: 'excited',
      sourceReturnImpact: 'shielded',
      durationMs: 3000,
    },
    'earth/blood-eclipse': {
      id: 'earth/blood-eclipse',
      source: 'earth',
      targetMode: 'self',
      weight: 0.85,
      labelVi: 'Trái Đất & Trăng Máu Nguyệt Thực',
      tone: 'hot',
      sourceCallout: 'TRĂNG MÁU NGẦU!',
      sourceExpr: 'excited',
      moonMood: 'blood',
      durationMs: 3400,
    },
    'earth/cozy-tide': {
      id: 'earth/cozy-tide',
      source: 'earth',
      targetMode: 'self',
      weight: 0.75,
      labelVi: 'Trái Đất & Trăng Ngủ Thủy Triều',
      tone: 'cool',
      sourceCallout: 'NGỦ NGON...',
      sourceExpr: 'sleep',
      moonMood: 'cozy',
      durationMs: 3600,
    },
    'pluto/heart-pulse': {
      id: 'pluto/heart-pulse',
      source: 'pluto',
      targetMode: 'other',
      weight: 1.0,
      labelVi: 'Diêm Vương bắn trái tim',
      tone: 'love',
      sourceCallout: 'TẶNG TIM ♥',
      sourceExpr: 'pluto/heart-glow',
      projectile: 'heart',
      targetExpr: 'love',
      targetImpact: 'love',
      targetCallout: 'YÊU QUÁ ♥',
      durationMs: 3000,
    },
    'moons/flex-off': {
      id: 'moons/flex-off',
      source: 'jupiter',
      targetMode: 'multi',
      weight: 1.05,
      labelVi: 'Khoe Mặt Trăng vs Bộ Đôi 0 Trăng',
      tone: 'sun',
      sourceCallout: '95 MẶT TRĂNG NÈ! 👑',
      sourceExpr: 'smug',
      durationMs: 5400,
    },
    'sun/total-eclipse': {
      id: 'sun/total-eclipse',
      source: 'sun',
      targetMode: 'multi',
      weight: 0.95,
      labelVi: 'Nhật Thực Toàn Hệ (Diamond Ring)',
      tone: 'sun',
      sourceCallout: 'NHẬT THỰC KIM CƯƠNG! ✨',
      sourceExpr: 'sun/diamond-eclipse',
      durationMs: 5200,
    },
    'idle/yawn-chain': {
      id: 'idle/yawn-chain',
      source: 'uranus',
      targetMode: 'multi',
      weight: 0.9,
      labelVi: 'Ngáp Lây Toàn Hệ',
      tone: 'cool',
      sourceCallout: 'NGÁP... 🥱',
      sourceExpr: 'sleep',
      durationMs: 4800,
    },
  };

  const INTERACTION_IDS = Object.keys(INTERACTION_CATALOG);
  const ICE_PLANETS = ['uranus', 'neptune', 'pluto'];
  const HOT_BODIES = ['sun', 'mercury', 'venus'];
  const MOON_PLANETS = ['earth', 'mars', 'jupiter', 'saturn', 'uranus', 'neptune', 'pluto'];
  const MOONLESS_PLANETS = ['mercury', 'venus'];

  function setAttr(el, name, val) {
    if (!el) return;
    if (typeof el.setAttribute === 'function') {
      el.setAttribute(name, String(val));
    } else if (el._attrs) {
      el._attrs[name] = String(val);
    }
  }

  function removeAttr(el, name) {
    if (!el) return;
    if (typeof el.removeAttribute === 'function') {
      el.removeAttribute(name);
    } else if (el._attrs) {
      delete el._attrs[name];
    }
  }

  function isReducedMotion() {
    return (
      typeof window !== 'undefined' &&
      typeof window.matchMedia === 'function' &&
      window.matchMedia('(prefers-reduced-motion: reduce)').matches
    );
  }

  function createDirector(options) {
    const opts = options || {};
    const manualTimers = Boolean(opts.manualTimers);
    const onLog = typeof opts.onLog === 'function' ? opts.onLog : null;
    const explicitRingApi = opts.ringApi || null;
    const motionCtrl = opts.motionCtrl || null;
    const canParticipate = typeof opts.canParticipate === 'function' ? opts.canParticipate : null;
    let captionsEnabled = opts.captionsEnabled !== undefined ? Boolean(opts.captionsEnabled) : true;
    let autoRandom = false;
    let autoIntervalMs = opts.intervalMs || 5400;
    let destroyed = false;
    let lastEventId = null;
    let seq = 0;

    const participants = new Map();
    const activeLocks = new Map();
    const realTimers = new Set();
    const activeCallouts = new Set();
    let virtualNow = 0;
    let virtualQueue = [];
    let autoHandle = null;
    let stageEl = null;
    let calloutRafId = null;
    let viewportSyncBound = false;

    function schedule(fn, delayMs) {
      if (destroyed) return null;
      const d = Math.max(0, Number(delayMs) || 0);
      if (manualTimers) {
        const entry = { at: virtualNow + d, fn: fn, cancelled: false };
        virtualQueue.push(entry);
        virtualQueue.sort(function (a, b) {
          return a.at - b.at;
        });
        return entry;
      }
      const id = setTimeout(function () {
        realTimers.delete(id);
        if (!destroyed) fn();
      }, d);
      realTimers.add(id);
      return id;
    }

    function cancelTimer(handle) {
      if (!handle) return;
      if (manualTimers) {
        handle.cancelled = true;
      } else {
        clearTimeout(handle);
        realTimers.delete(handle);
      }
    }

    function advance(ms) {
      if (!manualTimers || destroyed) return;
      const targetTime = virtualNow + Math.max(0, Number(ms) || 0);
      while (virtualQueue.length > 0 && virtualQueue[0].at <= targetTime) {
        const next = virtualQueue.shift();
        if (next.cancelled) continue;
        virtualNow = next.at;
        next.fn();
      }
      virtualNow = targetTime;
    }

    function ensureStage() {
      if (typeof document === 'undefined' || !document.body) return null;
      if (stageEl && stageEl.isConnected) return stageEl;
      stageEl = document.createElement('div');
      stageEl.className = 'solar-fx-stage';
      stageEl.setAttribute('aria-hidden', 'true');
      document.body.appendChild(stageEl);
      return stageEl;
    }

    function getAnchorPoint(planetId) {
      const p = participants.get(planetId);
      if (!p) return null;
      const el = p.getMount ? p.getMount() : p.mountEl;
      if (!el || typeof el.getBoundingClientRect !== 'function') return null;
      const rect = el.getBoundingClientRect();
      if (!rect || (rect.width === 0 && rect.height === 0)) return null;
      return {
        x: rect.left + rect.width * 0.5,
        y: rect.top + rect.height * 0.5,
        top: rect.top,
        width: rect.width,
        height: rect.height,
      };
    }

    function getSvgEl(planetId) {
      const p = participants.get(planetId);
      if (!p) return null;
      return p.getSvg ? p.getSvg() : p.svgEl || null;
    }

    function resolveRingApi() {
      if (explicitRingApi) return explicitRingApi;
      if (typeof globalThis !== 'undefined' && globalThis.SolarRingSystem) {
        return globalThis.SolarRingSystem;
      }
      return null;
    }

    function isEligible(planetId, force) {
      if (!participants.has(planetId)) return false;
      if (force || !canParticipate) return true;
      return Boolean(canParticipate(planetId));
    }

    function acquireParticipant(planetId) {
      const p = participants.get(planetId);
      if (!p) return null;
      let lock = activeLocks.get(planetId);
      if (!lock) {
        lock = {
          count: 0,
          savedExpr: p.getExpression ? p.getExpression() : null,
          savedRingSpec: null,
          ringModified: false,
        };
        activeLocks.set(planetId, lock);
      }
      lock.count += 1;
      return lock;
    }

    function interruptParticipant(planetId) {
      const key = String(planetId || '');
      const lock = activeLocks.get(key);
      if (!lock) return false;
      activeLocks.delete(key);
      const svg = getSvgEl(key);
      if (svg) {
        removeAttr(svg, 'data-impact');
        removeAttr(svg, 'data-moon-mood-lock');
        removeAttr(svg, 'data-hidden-moons');
      }
      restoreTempRing(key, lock);
      return true;
    }

    function applyTempRing(planetId, ringSpec) {
      const rApi = resolveRingApi();
      const svg = getSvgEl(planetId);
      const lock = activeLocks.get(planetId);
      if (!rApi || !svg) return null;
      if (lock && !lock.ringModified) {
        lock.savedRingSpec = rApi.readRingSpecFromSvg(svg, planetId);
        lock.ringModified = true;
      }
      return rApi.applyRingToSvg(svg, ringSpec, planetId);
    }

    function restoreTempRing(planetId, lock) {
      if (!lock || !lock.ringModified || !lock.savedRingSpec) return;
      const rApi = resolveRingApi();
      const svg = getSvgEl(planetId);
      if (rApi && svg) {
        rApi.applyRingToSvg(svg, lock.savedRingSpec, planetId);
      }
      lock.ringModified = false;
      lock.savedRingSpec = null;
    }

    function releaseParticipant(planetId) {
      const p = participants.get(planetId);
      const lock = activeLocks.get(planetId);
      if (!lock) return;
      lock.count -= 1;
      if (lock.count <= 0) {
        activeLocks.delete(planetId);
        const svg = getSvgEl(planetId);
        if (svg) {
          removeAttr(svg, 'data-impact');
          removeAttr(svg, 'data-moon-mood-lock');
          removeAttr(svg, 'data-hidden-moons');
        }
        if (p && p.restoreExpression && lock.savedExpr !== null) {
          p.restoreExpression(lock.savedExpr);
        }
        restoreTempRing(planetId, lock);
      }
    }

    function setTempExpression(planetId, exprId) {
      if (!activeLocks.has(planetId)) return;
      const p = participants.get(planetId);
      if (!p || !exprId) return;
      if (typeof p.setExpression === 'function') {
        p.setExpression(exprId);
      }
    }

    function setImpact(planetId, impactName) {
      if (!activeLocks.has(planetId)) return;
      const svg = getSvgEl(planetId);
      if (!svg) return;
      if (impactName) {
        setAttr(svg, 'data-impact', impactName);
      } else {
        removeAttr(svg, 'data-impact');
      }
    }

    function setMoonLock(planetId, mood) {
      if (planetId !== 'earth' || !activeLocks.has('earth')) return;
      const svg = getSvgEl('earth');
      if (!svg) return;
      if (mood) {
        setAttr(svg, 'data-moon-mood-lock', mood);
        setAttr(svg, 'data-moon-mood', mood);
      } else {
        removeAttr(svg, 'data-moon-mood-lock');
      }
    }

    function setHiddenMoons(planetId, moonsStr) {
      const svg = getSvgEl(planetId);
      if (!svg) return;
      if (moonsStr) {
        setAttr(svg, 'data-hidden-moons', moonsStr);
      } else {
        removeAttr(svg, 'data-hidden-moons');
      }
    }

    function positionCallout(rec) {
      if (!rec || !rec.el || !rec.el.parentNode) return false;
      const pt = getAnchorPoint(rec.planetId);
      if (!pt) return false;
      const rawTop = pt.top + 8;
      const visibleAtTop = pt.top + pt.height > 20 && pt.top < 20;
      const finalTop = visibleAtTop ? Math.max(28, rawTop) : rawTop;
      rec.el.style.left = Math.round(pt.x) + 'px';
      rec.el.style.top = Math.round(finalTop) + 'px';
      return true;
    }

    function syncAllCallouts() {
      activeCallouts.forEach(function (rec) {
        if (!rec.el || !rec.el.parentNode) {
          activeCallouts.delete(rec);
          return;
        }
        positionCallout(rec);
      });
    }

    function onViewportMove() {
      if (destroyed || activeCallouts.size === 0) return;
      syncAllCallouts();
    }

    function bindViewportSync() {
      if (viewportSyncBound || typeof window === 'undefined' || typeof window.addEventListener !== 'function') return;
      viewportSyncBound = true;
      window.addEventListener('scroll', onViewportMove, { passive: true, capture: true });
      window.addEventListener('resize', onViewportMove, { passive: true });
    }

    function unbindViewportSync() {
      if (!viewportSyncBound || typeof window === 'undefined' || typeof window.removeEventListener !== 'function') return;
      viewportSyncBound = false;
      window.removeEventListener('scroll', onViewportMove, { capture: true });
      window.removeEventListener('resize', onViewportMove);
    }

    function stopCalloutLoop() {
      if (calloutRafId !== null && typeof cancelAnimationFrame === 'function') {
        cancelAnimationFrame(calloutRafId);
      }
      calloutRafId = null;
    }

    function scheduleCalloutLoop() {
      if (destroyed || activeCallouts.size === 0 || calloutRafId !== null) return;
      if (typeof requestAnimationFrame !== 'function') return;
      calloutRafId = requestAnimationFrame(function () {
        calloutRafId = null;
        if (destroyed || activeCallouts.size === 0) return;
        syncAllCallouts();
        if (activeCallouts.size > 0) {
          scheduleCalloutLoop();
        }
      });
    }

    function spawnCallout(planetId, text, tone, durationMs) {
      if (!captionsEnabled || !text || typeof document === 'undefined') return;
      const stage = ensureStage();
      const pt = getAnchorPoint(planetId);
      if (!stage || !pt) return;
      const bubble = document.createElement('div');
      bubble.className = 'solar-comic-callout';
      if (tone) bubble.setAttribute('data-tone', tone);
      bubble.textContent = text;
      stage.appendChild(bubble);
      const rec = { planetId: planetId, el: bubble };
      positionCallout(rec);
      activeCallouts.add(rec);
      bindViewportSync();
      scheduleCalloutLoop();
      schedule(function () {
        activeCallouts.delete(rec);
        if (bubble.parentNode) bubble.parentNode.removeChild(bubble);
        if (activeCallouts.size === 0) stopCalloutLoop();
      }, durationMs || 1500);
    }

    function spawnStationaryFx(planetId, svgKey, durationMs, driftY) {
      if (typeof document === 'undefined' || isReducedMotion()) return;
      const stage = ensureStage();
      const pt = getAnchorPoint(planetId);
      const markup = PROJECTILE_SVGS[svgKey];
      if (!stage || !pt || !markup) return;
      let lastPt = pt;
      const node = document.createElement('div');
      node.className = 'solar-fx-node';
      node.innerHTML = markup;
      node.style.transform =
        'translate(' + Math.round(lastPt.x) + 'px, ' + Math.round(lastPt.y) + 'px) translate(-50%, -50%) scale(0.75)';
      stage.appendChild(node);
      if (typeof requestAnimationFrame === 'function') {
        const start = performance.now();
        const dur = Math.max(180, durationMs || 650);
        const dy = Number(driftY) || 0;
        function tick(now) {
          if (destroyed || !node.parentNode) return;
          const livePt = getAnchorPoint(planetId);
          if (livePt) lastPt = livePt;
          const u = Math.min(1, (now - start) / dur);
          const sc = dy < 0 ? 0.85 + u * 0.35 : 0.75 + Math.sin(u * Math.PI) * 0.48;
          const alpha = u < 0.7 ? 1 : Math.max(0, 1 - (u - 0.7) / 0.3);
          node.style.opacity = String(alpha.toFixed(2));
          node.style.transform =
            'translate(' +
            Math.round(lastPt.x) +
            'px, ' +
            Math.round(lastPt.y + dy * u) +
            'px) translate(-50%, -50%) scale(' +
            sc.toFixed(2) +
            ')';
          if (u < 1) {
            requestAnimationFrame(tick);
          } else if (node.parentNode) {
            node.parentNode.removeChild(node);
          }
        }
        requestAnimationFrame(tick);
        schedule(function () {
          if (node.parentNode) node.parentNode.removeChild(node);
        }, dur + 120);
      } else {
        schedule(function () {
          if (node.parentNode) node.parentNode.removeChild(node);
        }, durationMs || 650);
      }
    }

    function launchProjectile(fromPlanet, toPlanet, svgKey, flightMs, launchOpts) {
      if (typeof document === 'undefined' || isReducedMotion()) return;
      const stage = ensureStage();
      const p0 = getAnchorPoint(fromPlanet);
      const p1 = getAnchorPoint(toPlanet);
      const markup = PROJECTILE_SVGS[svgKey];
      if (!stage || !p0 || !p1 || !markup) return;
      const cfg = launchOpts || {};
      const arcLift = cfg.arcLift !== undefined ? cfg.arcLift : -54;
      const spinSpeed = cfg.spinSpeed || 0;
      const alignDir = cfg.alignDir !== false;
      const offsetY = cfg.offsetY || 0;

      const node = document.createElement('div');
      node.className = 'solar-fx-node';
      node.innerHTML = markup;
      stage.appendChild(node);

      if (typeof requestAnimationFrame !== 'function') {
        schedule(function () {
          if (node.parentNode) node.parentNode.removeChild(node);
        }, flightMs);
        return;
      }

      let lastP0 = p0;
      let lastP1 = p1;
      const start = performance.now();
      const dur = Math.max(220, flightMs || 620);

      function tick(now) {
        if (destroyed || !node.parentNode) return;
        const liveP0 = getAnchorPoint(fromPlanet);
        const liveP1 = getAnchorPoint(toPlanet);
        if (liveP0) lastP0 = liveP0;
        if (liveP1) lastP1 = liveP1;
        const mx = (lastP0.x + lastP1.x) * 0.5;
        const my = Math.min(lastP0.y, lastP1.y) + arcLift + offsetY;
        const t = Math.min(1, (now - start) / dur);
        const inv = 1 - t;
        const x = inv * inv * lastP0.x + 2 * inv * t * mx + t * t * lastP1.x;
        const y = inv * inv * (lastP0.y + offsetY) + 2 * inv * t * my + t * t * lastP1.y;
        let deg = 0;
        if (spinSpeed) {
          deg = t * spinSpeed;
        } else if (alignDir) {
          const dx = 2 * inv * (mx - lastP0.x) + 2 * t * (lastP1.x - mx);
          const dy = 2 * inv * (my - (lastP0.y + offsetY)) + 2 * t * (lastP1.y - my);
          deg = (Math.atan2(dy, dx) * 180) / Math.PI;
        }
        const scale = 0.78 + Math.sin(t * Math.PI) * 0.28;
        node.style.transform =
          'translate(' +
          x.toFixed(1) +
          'px, ' +
          y.toFixed(1) +
          'px) translate(-50%, -50%) rotate(' +
          deg.toFixed(1) +
          'deg) scale(' +
          scale.toFixed(2) +
          ')';
        if (t < 1) {
          requestAnimationFrame(tick);
        } else if (node.parentNode) {
          node.parentNode.removeChild(node);
        }
      }
      requestAnimationFrame(tick);
    }

    function emitLog(summary) {
      if (onLog) onLog(summary);
    }

    function pickTarget(sourcePlanet, explicitTarget, force) {
      if (explicitTarget && explicitTarget !== sourcePlanet && isEligible(explicitTarget, force)) {
        return explicitTarget;
      }
      const candidates = Array.from(participants.keys()).filter(function (id) {
        return id !== sourcePlanet && isEligible(id, force);
      });
      if (candidates.length === 0) return null;
      return candidates[Math.floor(Math.random() * candidates.length)];
    }

    function focusTeamOn(planetId, durationMs) {
      if (!motionCtrl || typeof motionCtrl.setFocusPoint !== 'function') return;
      const pt = getAnchorPoint(planetId);
      const svg = getSvgEl(planetId);
      if (pt) {
        motionCtrl.setFocusPoint(pt.x, pt.y, durationMs || 2200, svg);
      }
    }

    function runSolarFlare(def, explicitTarget, force) {
      if (!isEligible('sun', force)) return null;
      const targets = explicitTarget && explicitTarget !== 'sun' && isEligible(explicitTarget, force)
        ? [explicitTarget]
        : Array.from(participants.keys()).filter(function (id) {
            return id !== 'sun' && isEligible(id, force);
          });
      if (targets.length === 0) return null;

      acquireParticipant('sun');
      setTempExpression('sun', 'sun/flare');
      focusTeamOn('sun', 2400);
      spawnCallout('sun', def.sourceCallout, 'sun', 1400);

      targets.forEach(function (tId, idx) {
        acquireParticipant(tId);
        const delay = 140 + idx * 75;
        schedule(function () {
          launchProjectile('sun', tId, 'solar-wave', 540, { arcLift: -28 });
        }, delay);
        schedule(function () {
          if (tId === 'earth') {
            setTempExpression('earth', 'earth/shield-aurora');
            setImpact('earth', 'shielded');
            setMoonLock('earth', 'blood');
            spawnCallout('earth', 'BẬT KHIÊN!', 'cool', 1600);
          } else if (tId === 'mars') {
            setTempExpression('mars', 'mars/hold-air');
            setImpact('mars', 'tremble');
            spawnCallout('mars', 'KHÍ QUYỂN ƠI!', 'hot', 1600);
          } else if (tId === 'mercury') {
            setTempExpression('mercury', 'mercury/baked-freeze');
            setImpact('mercury', 'hot');
            spawnCallout('mercury', 'NÓNG QUÁ!', 'hot', 1500);
            schedule(function () {
              setImpact('mercury', 'cooling');
              spawnStationaryFx('mercury', 'steam', 1100, -28);
            }, 1050);
          } else {
            setTempExpression(tId, 'hype');
            setImpact(tId, 'tremble');
          }
        }, delay + 520);
        schedule(function () {
          releaseParticipant(tId);
        }, def.durationMs);
      });

      schedule(function () {
        releaseParticipant('sun');
      }, def.durationMs);

      const summary = {
        seq: ++seq,
        id: def.id,
        source: 'sun',
        targets: targets,
        text: '☀️ Sun tung Bão Mặt Trời quét qua ' + targets.length + ' hành tinh (Earth bật khiên, Mars mất khí quyển)!',
      };
      emitLog(summary);
      return summary;
    }

    function runJupiterCometThrow(def, explicitTarget, runOpts) {
      const cfg = runOpts || {};
      const force = Boolean(cfg.force);
      if (!isEligible('jupiter', force)) return null;
      const target = pickTarget('jupiter', explicitTarget, force);
      if (!target) return null;
      const earthDeflects =
        target === 'earth' &&
        (cfg.earthDeflect !== undefined ? Boolean(cfg.earthDeflect) : Math.random() < 0.45);
      const earthRebounds =
        earthDeflects &&
        (cfg.earthRebound !== undefined ? Boolean(cfg.earthRebound) : Math.random() < 0.35);

      acquireParticipant('jupiter');
      acquireParticipant(target);

      setTempExpression('jupiter', 'jupiter/slingshot');
      focusTeamOn('jupiter', 2600);
      spawnCallout('jupiter', def.sourceCallout, 'sun', 1100);

      schedule(function () {
        launchProjectile('jupiter', target, 'comet', 620, { arcLift: -68 });
        if (earthDeflects) {
          setTempExpression('earth', 'earth/shield-aurora');
          setMoonLock('earth', 'blood');
          spawnCallout('earth', 'ĐỠ KHIÊN!', 'cool', 1300);
        } else {
          setTempExpression(target, 'scared');
          setImpact(target, 'tremble');
          setMoonLock(target, 'panic');
          spawnCallout(target, 'Ơ KÌA?!', 'hot', 620);
        }
      }, 360);

      schedule(function () {
        if (earthDeflects) {
          setImpact('earth', 'shielded');
          spawnStationaryFx('earth', 'burst', 420, 0);
          if (earthRebounds) {
            spawnCallout('earth', 'PHẢN ĐÒN!! ⚡', 'cool', 1400);
            launchProjectile('earth', 'jupiter', 'comet', 580, { arcLift: -72 });
            focusTeamOn('jupiter', 2000);
          } else {
            spawnCallout('earth', 'CHẶN ĐƯỢC!', 'cool', 1500);
          }
        } else {
          setTempExpression(target, 'error');
          setImpact(target, 'hot');
          setMoonLock(target, 'panic');
          spawnStationaryFx(target, 'burst', 520, 0);
          spawnCallout(target, 'BÙM!!', 'hot', 1200);
        }
      }, 980);

      if (earthRebounds) {
        schedule(function () {
          setTempExpression('jupiter', 'jupiter/bruised');
          setImpact('jupiter', 'hot');
          spawnStationaryFx('jupiter', 'burst', 520, 0);
          spawnCallout('jupiter', 'ỐI! BẬT NGƯỢC!!', 'hot', 1500);
        }, 1560);
        schedule(function () {
          setImpact('jupiter', 'cooling');
          spawnStationaryFx('jupiter', 'steam', 1300, -34);
        }, 2600);
      }

      schedule(function () {
        if (!earthDeflects) {
          setTempExpression(target, 'confused');
          setImpact(target, 'cooling');
          spawnStationaryFx(target, 'steam', 1500, -34);
          spawnCallout(target, 'XÌ KHÓI...', 'hot', 1200);
        }
      }, 2250);

      schedule(function () {
        releaseParticipant('jupiter');
        releaseParticipant(target);
      }, def.durationMs);

      const summary = {
        seq: ++seq,
        id: def.id,
        source: 'jupiter',
        targets: [target],
        deflected: earthDeflects,
        rebounded: earthRebounds,
        text: earthRebounds
          ? '⚡ Earth bật khiên cực quang PHẢN ĐÒN Sao Chổi bật ngược trúng thẳng Jupiter → bầm mắt dán băng cá nhân!'
          : earthDeflects
            ? '☄️ Jupiter ném Sao Chổi vào Earth — Earth bật khiên cực quang chặn gọn!'
            : '☄️ Jupiter ném Sao Chổi trúng ' + target + ' → BÙM! Hóa đỏ rực rồi nguội dần bốc khói!',
      };
      emitLog(summary);
      return summary;
    }

    function runSelfInteraction(def, force) {
      if (!isEligible(def.source, force)) return null;
      acquireParticipant(def.source);
      setTempExpression(def.source, def.sourceExpr);
      focusTeamOn(def.source, 2400);
      if (def.moonMood) {
        setMoonLock(def.source, def.moonMood);
      }
      spawnCallout(def.source, def.sourceCallout, def.tone, 1800);
      schedule(function () {
        releaseParticipant(def.source);
      }, def.durationMs);

      const summary = {
        seq: ++seq,
        id: def.id,
        source: def.source,
        targets: [def.source],
        text: '🌙 ' + def.labelVi + ' (' + def.source + ')',
      };
      emitLog(summary);
      return summary;
    }

    function runStandardPair(def, explicitTarget, force) {
      if (!isEligible(def.source, force)) return null;
      const target = pickTarget(def.source, explicitTarget, force);
      if (!target) return null;

      acquireParticipant(def.source);
      acquireParticipant(target);

      setTempExpression(def.source, def.sourceExpr);
      focusTeamOn(def.source, 2200);
      spawnCallout(def.source, def.sourceCallout, def.tone, 1200);

      const count = def.projectileCount || 1;
      for (let i = 0; i < count; i += 1) {
        (function (idx) {
          schedule(function () {
            launchProjectile(def.source, target, def.projectile, 580, {
              arcLift: -48 - idx * 14,
              offsetY: (idx - (count - 1) * 0.5) * 10,
              spinSpeed: def.projectile === 'ice-crystal' ? 320 : 0,
            });
          }, 220 + idx * 140);
        })(i);
      }

      const isHeatOnIce = def.id === 'venus/sauna-wave' && ICE_PLANETS.indexOf(target) !== -1;
      const isIceOnHot = def.id === 'saturn/ice-shower' && HOT_BODIES.indexOf(target) !== -1;
      const thermalShock = isHeatOnIce || isIceOnHot;

      schedule(function () {
        if (isHeatOnIce) {
          setTempExpression(target, 'scared');
          setImpact(target, 'warm');
          spawnStationaryFx(target, 'steam', 1300, -30);
          spawnCallout(target, 'TAN BĂNG MẤT!!', 'hot', 1500);
        } else if (isIceOnHot) {
          setTempExpression(target, 'confused');
          setImpact(target, 'cooling');
          spawnStationaryFx(target, 'steam', 1300, -30);
          spawnCallout(target, 'XÈO XÈO!!', 'cool', 1500);
        } else {
          if (def.targetExpr) setTempExpression(target, def.targetExpr);
          if (def.targetImpact) setImpact(target, def.targetImpact);
          spawnCallout(target, def.targetCallout, def.tone, 1450);
        }
        if (def.returnProjectile) {
          launchProjectile(target, def.source, def.returnProjectile, 560, {
            arcLift: -44,
          });
        }
      }, 800);

      if (def.returnProjectile && (def.sourceReturnExpr || def.sourceReturnImpact)) {
        schedule(function () {
          if (def.sourceReturnExpr) setTempExpression(def.source, def.sourceReturnExpr);
          if (def.sourceReturnImpact) setImpact(def.source, def.sourceReturnImpact);
        }, 1360);
      }

      if (def.targetExprFollowup) {
        schedule(function () {
          setTempExpression(target, def.targetExprFollowup);
        }, 1650);
      }

      schedule(function () {
        releaseParticipant(def.source);
        releaseParticipant(target);
      }, def.durationMs);

      const summary = {
        seq: ++seq,
        id: def.id,
        source: def.source,
        targets: [target],
        thermalShock: thermalShock,
        text: isHeatOnIce
          ? '💨 Nóng gặp Lạnh! Sóng nhiệt Venus thổi trúng hành tinh băng ' + target + ' → xì khói tan băng!'
          : isIceOnHot
            ? '💨 Lạnh gặp Nóng! Mưa băng Saturn rơi trúng ' + target + ' → xèo xèo bốc khói trắng!'
            : def.id === 'earth/satellite-ping'
              ? '📡 Trái Đất gửi PING! → ' + target + ' đáp PONG!'
              : '✨ ' + def.labelVi + ' → ' + target + ' (' + (def.targetCallout || '') + ')',
      };
      emitLog(summary);
      return summary;
    }

    function runMarsPhobosRing(def, explicitTarget, force) {
      if (!isEligible('mars', force)) return null;
      let rival = null;
      if (explicitTarget && explicitTarget !== 'mars' && isEligible(explicitTarget, force)) {
        rival = explicitTarget;
      } else {
        const ringed = ['saturn', 'uranus'].filter(function (id) {
          return isEligible(id, force);
        });
        if (ringed.length > 0) {
          rival = ringed[Math.floor(Math.random() * ringed.length)];
        } else {
          rival = pickTarget('mars', null, force);
        }
      }

      const spectators = Array.from(participants.keys()).filter(function (id) {
        return id !== 'mars' && isEligible(id, force);
      });

      acquireParticipant('mars');
      spectators.forEach(function (id) {
        acquireParticipant(id);
      });

      if (rival) {
        setTempExpression(rival, 'smug');
        spawnCallout(rival, 'NHẪN XỊN KHÔNG? ✨', 'cool', 1550);
      }
      setTempExpression('mars', 'alert');
      focusTeamOn('mars', 3200);
      spawnCallout('mars', def.sourceCallout, 'hot', 1500);

      schedule(function () {
        setTempExpression('mars', 'hype');
        setHiddenMoons('mars', 'phobos');
        spawnStationaryFx('mars', 'phobos-crack', 1100, -24);
        spawnCallout('mars', 'RẮC!! ROCHE LIMIT!', 'sun', 1200);
      }, 1600);

      if (spectators.length > 0) {
        schedule(function () {
          spectators.forEach(function (id) {
            if (id === 'earth') {
              setTempExpression('earth', 'scared');
              setMoonLock('earth', 'panic');
            } else if (id !== rival && id !== 'jupiter') {
              setTempExpression(id, 'scared');
            }
          });
        }, 1900);
      }

      schedule(function () {
        setTempExpression('mars', 'smug');
        const rApi = resolveRingApi();
        if (rApi) {
          const marsDebris = Object.assign({}, rApi.getDefaultRingSpec('mars'), { enabled: true });
          applyTempRing('mars', marsDebris);
        }
        setImpact('mars', 'ring-craft');
        spawnCallout('mars', 'NHẪN TỰ CHẾ! 😎', 'sun', 3800);
      }, 2850);

      if (spectators.length > 0) {
        schedule(function () {
          spectators.forEach(function (id) {
            if (id === rival || id === 'saturn' || id === 'uranus') {
              setTempExpression(id, 'confused');
            } else if (id === 'earth') {
              setTempExpression('earth', 'scared');
              setMoonLock('earth', 'panic');
            } else if (id === 'jupiter') {
              setTempExpression('jupiter', 'excited');
            } else if (id === 'sun') {
              setTempExpression('sun', 'confused');
            } else {
              setTempExpression(id, 'scared');
            }
          });
        }, 3100);
      }

      schedule(function () {
        setImpact('mars', 'ring-fade');
      }, 7400);

      schedule(function () {
        releaseParticipant('mars');
        spectators.forEach(function (id) {
          releaseParticipant(id);
        });
      }, def.durationMs);

      const summary = {
        seq: ++seq,
        id: def.id,
        source: 'mars',
        targets: spectators.length > 0 ? spectators : ['mars'],
        text: rival
          ? '🪨 Thấy ' + rival + ' khoe nhẫn, Mars ghen tị xé luôn Phobos ở giới hạn Roche để tự đeo nhẫn đá bụi — cả hệ trố mắt nhìn!'
          : '🪨 Mars xé Phobos ở giới hạn Roche để tự chế vành đai đá bụi!',
      };
      emitLog(summary);
      return summary;
    }

    function runMoonFlexOff(def, force) {
      const allIds = Array.from(participants.keys()).filter(function (id) {
        return isEligible(id, force);
      });
      if (allIds.length === 0) return null;
      const flexers = MOON_PLANETS.filter(function (id) {
        return isEligible(id, force);
      });
      const moonless = MOONLESS_PLANETS.filter(function (id) {
        return isEligible(id, force);
      });
      if (flexers.length === 0) return null;

      allIds.forEach(function (id) {
        acquireParticipant(id);
      });

      const lead = participants.has('jupiter') ? 'jupiter' : flexers[0];
      setTempExpression(lead, 'smug');
      focusTeamOn(lead, 2000);
      spawnCallout(lead, def.sourceCallout, 'sun', 1700);

      schedule(function () {
        flexers.forEach(function (id) {
          if (id === lead) return;
          setTempExpression(id, id === 'earth' || id === 'pluto' ? 'excited' : 'smug');
        });
        if (participants.has('saturn') && lead !== 'saturn') {
          spawnCallout('saturn', 'TA 146 MẶT TRĂNG! ✨', 'cool', 1600);
        }
        if (participants.has('earth') && lead !== 'earth') {
          spawnCallout('earth', 'TRĂNG TO NHẤT! 🌙', 'cool', 1600);
        }
      }, 450);

      schedule(function () {
        if (participants.has('mercury')) {
          setTempExpression('mercury', 'confused');
          spawnCallout('mercury', 'KHÔNG CÓ TRĂNG...', 'hot', 1800);
          focusTeamOn('mercury', 1600);
        }
        if (participants.has('venus')) {
          setTempExpression('venus', 'angry');
          spawnCallout('venus', 'AI CẦN ĐÂU!! 😤', 'hot', 1850);
        }
        if (participants.has('sun')) {
          setTempExpression('sun', 'confused');
        }
      }, 1450);

      schedule(function () {
        if (participants.has('venus')) {
          spawnStationaryFx('venus', 'steam', 1100, -28);
        }
        if (participants.has('mercury')) {
          setTempExpression('mercury', 'angry');
        }
      }, 3100);

      schedule(function () {
        allIds.forEach(function (id) {
          releaseParticipant(id);
        });
      }, def.durationMs);

      const summary = {
        seq: ++seq,
        id: def.id,
        source: lead,
        targets: moonless.length > 0 ? moonless : flexers,
        flexers: flexers,
        moonless: moonless,
        text: '🌙 Hội 7 hành tinh có mặt trăng đồng loạt khoe trăng — bộ đôi không mặt trăng Mercury & Venus dỗi xì khói!',
      };
      emitLog(summary);
      return summary;
    }

    function runTotalEclipse(def, force) {
      if (!isEligible('sun', force)) return null;
      const others = Array.from(participants.keys()).filter(function (id) {
        return id !== 'sun' && isEligible(id, force);
      });
      acquireParticipant('sun');
      others.forEach(function (id) {
        acquireParticipant(id);
      });

      focusTeamOn('sun', 3600);
      if (participants.has('earth')) {
        setTempExpression('earth', 'excited');
        setMoonLock('earth', 'blood');
        spawnCallout('earth', 'MẶT TRĂNG CHẮN RỒI! 🌑', 'cool', 1400);
      }

      schedule(function () {
        setTempExpression('sun', 'sun/diamond-eclipse');
        spawnCallout('sun', def.sourceCallout, 'sun', 2800);
        others.forEach(function (id) {
          setImpact(id, 'eclipse-dim');
          if (id === 'earth' || id === 'venus' || id === 'pluto' || id === 'neptune') {
            setTempExpression(id, 'love');
          } else {
            setTempExpression(id, 'excited');
          }
        });
        if (participants.has('pluto')) {
          spawnCallout('pluto', 'ĐẸP QUÁ ♥', 'love', 1800);
        }
        if (participants.has('saturn')) {
          spawnCallout('saturn', 'VÒNG KIM CƯƠNG! ✨', 'cool', 1800);
        }
      }, 650);

      schedule(function () {
        releaseParticipant('sun');
        others.forEach(function (id) {
          releaseParticipant(id);
        });
      }, def.durationMs);

      const summary = {
        seq: ++seq,
        id: def.id,
        source: 'sun',
        targets: others.length > 0 ? others : ['sun'],
        text: '🌑 Nhật Thực Toàn Hệ! Sun lóe Vòng Kim Cương, cả hệ tối dịu và mắt sáng rực cùng ngắm!',
      };
      emitLog(summary);
      return summary;
    }

    function runYawnChain(def, explicitTarget, runOpts) {
      const cfg = runOpts || {};
      const force = Boolean(cfg.force);
      const allIds = Array.from(participants.keys()).filter(function (id) {
        return isEligible(id, force);
      });
      if (allIds.length === 0) return null;
      const starter =
        cfg.starterPlanet && isEligible(cfg.starterPlanet, force)
          ? cfg.starterPlanet
          : isEligible('uranus', force)
            ? 'uranus'
            : allIds[0];
      const pool = allIds.filter(function (id) {
        return id !== starter;
      });
      const catchers = [];
      if (explicitTarget && explicitTarget !== starter && isEligible(explicitTarget, force)) {
        catchers.push(explicitTarget);
      }
      const rest = pool.filter(function (id) {
        return catchers.indexOf(id) === -1;
      });
      while (catchers.length < 2 && rest.length > 0) {
        const pickIdx = Math.floor(Math.random() * rest.length);
        catchers.push(rest.splice(pickIdx, 1)[0]);
      }
      const group = [starter].concat(catchers);
      group.forEach(function (id) {
        acquireParticipant(id);
      });

      setTempExpression(starter, 'sleep');
      setMoonLock(starter, 'cozy');
      focusTeamOn(starter, 1800);
      spawnCallout(starter, def.sourceCallout, 'cool', 1500);

      if (catchers.length > 0) {
        schedule(function () {
          catchers.forEach(function (id) {
            setTempExpression(id, 'sleep');
            setMoonLock(id, 'cozy');
            spawnCallout(id, 'NGÁP LÂY... 💤', 'cool', 1400);
          });
        }, 800);
      }

      schedule(function () {
        group.forEach(function (id) {
          setTempExpression(id, 'alert');
          setMoonLock(id, null);
        });
        spawnCallout(starter, 'ỦA TỈNH RỒI!!', 'sun', 1350);
      }, 2600);

      schedule(function () {
        group.forEach(function (id) {
          releaseParticipant(id);
        });
      }, def.durationMs);

      const summary = {
        seq: ++seq,
        id: def.id,
        source: starter,
        targets: catchers.length > 0 ? catchers : [starter],
        text:
          catchers.length > 0
            ? '🥱 ' + starter + ' ngáp dài làm ' + catchers.join(' & ') + ' ngáp lây ngủ gật rồi cả bọn giật mình tỉnh giấc!'
            : '🥱 ' + starter + ' ngáp dài rồi giật mình tỉnh giấc!',
      };
      emitLog(summary);
      return summary;
    }

    function triggerA2APingPong(fromId, toId, runOpts) {
      if (destroyed || !fromId || !toId || fromId === toId) return null;
      if (!participants.has(fromId) || !participants.has(toId)) return null;
      const cfg = runOpts || {};
      const isPong = Boolean(cfg.isPong);
      const flightMs = Math.max(260, Number(cfg.flightMs) || 640);
      const svgKey = isPong ? 'radio-pong' : 'radio-ping';
      const p1 = getAnchorPoint(toId);
      const toSvg = getSvgEl(toId);
      if (motionCtrl && typeof motionCtrl.setFocusPoint === 'function' && p1) {
        motionCtrl.setFocusPoint(p1.x, p1.y, flightMs + 500, toSvg);
      }
      launchProjectile(fromId, toId, svgKey, flightMs, {
        arcLift: cfg.arcLift !== undefined ? cfg.arcLift : -62,
        alignDir: true,
      });
      if (cfg.showCaption && captionsEnabled) {
        spawnCallout(fromId, isPong ? 'PONG!' : 'PING!', 'cool', 900);
      }
      schedule(function () {
        const targetSvg = getSvgEl(toId);
        if (targetSvg && !activeLocks.has(toId)) {
          setAttr(targetSvg, 'data-impact', 'shielded');
          schedule(function () {
            if (!activeLocks.has(toId)) {
              const cur = getSvgEl(toId);
              if (cur && cur.getAttribute && cur.getAttribute('data-impact') === 'shielded') {
                removeAttr(cur, 'data-impact');
              }
            }
          }, 420);
        }
      }, flightMs);
      const summary = {
        seq: ++seq,
        id: isPong ? 'a2a/pong' : 'a2a/ping',
        source: fromId,
        targets: [toId],
        text: (isPong ? '📡 PONG: ' : '📡 PING: ') + fromId + ' → ' + toId,
      };
      emitLog(summary);
      return summary;
    }

    function trigger(eventId, runOpts) {
      if (destroyed) return null;
      const def = INTERACTION_CATALOG[eventId];
      if (!def) return null;
      const cfg = runOpts || {};
      const force = Boolean(cfg.force);
      lastEventId = eventId;
      if (def.id === 'sun/solar-flare') {
        return runSolarFlare(def, cfg.targetPlanet, force);
      }
      if (def.id === 'jupiter/comet-throw') {
        return runJupiterCometThrow(def, cfg.targetPlanet, cfg);
      }
      if (def.id === 'mars/phobos-ring') {
        return runMarsPhobosRing(def, cfg.targetPlanet, force);
      }
      if (def.id === 'moons/flex-off') {
        return runMoonFlexOff(def, force);
      }
      if (def.id === 'sun/total-eclipse') {
        return runTotalEclipse(def, force);
      }
      if (def.id === 'idle/yawn-chain') {
        return runYawnChain(def, cfg.targetPlanet, cfg);
      }
      if (def.targetMode === 'self') {
        return runSelfInteraction(def, force);
      }
      return runStandardPair(def, cfg.targetPlanet, force);
    }

    function triggerRandom() {
      if (destroyed || participants.size === 0) return null;
      const eligibleIds = Array.from(participants.keys()).filter(function (id) {
        return isEligible(id, false);
      });
      if (eligibleIds.length === 0) return null;
      const eligible = INTERACTION_IDS.filter(function (id) {
        const def = INTERACTION_CATALOG[id];
        if (def.id === 'moons/flex-off') {
          return MOON_PLANETS.some(function (m) {
            return isEligible(m, false);
          });
        }
        if (def.id === 'idle/yawn-chain') {
          return eligibleIds.length >= 1;
        }
        if (!isEligible(def.source, false)) return false;
        if (def.targetMode !== 'self' && eligibleIds.length < 2) return false;
        return true;
      });
      if (eligible.length === 0) return null;
      const pool =
        eligible.length > 1
          ? eligible.filter(function (id) {
              return id !== lastEventId;
            })
          : eligible;
      let totalW = 0;
      for (let i = 0; i < pool.length; i += 1) {
        totalW += INTERACTION_CATALOG[pool[i]].weight || 1;
      }
      let r = Math.random() * totalW;
      let picked = pool[0];
      for (let i = 0; i < pool.length; i += 1) {
        r -= INTERACTION_CATALOG[pool[i]].weight || 1;
        if (r <= 0) {
          picked = pool[i];
          break;
        }
      }
      return trigger(picked);
    }

    function scheduleNextAuto() {
      if (autoHandle) {
        cancelTimer(autoHandle);
        autoHandle = null;
      }
      if (!autoRandom || destroyed) return;
      const jitter = Math.round(autoIntervalMs * (0.82 + Math.random() * 0.42));
      autoHandle = schedule(function () {
        autoHandle = null;
        if (!autoRandom || destroyed) return;
        const hidden = typeof document !== 'undefined' && document.hidden;
        if (!hidden && !isReducedMotion()) {
          triggerRandom();
        }
        scheduleNextAuto();
      }, jitter);
    }

    function setAutoRandom(flag, intervalMs) {
      autoRandom = Boolean(flag);
      if (Number.isFinite(intervalMs) && intervalMs >= 1800) {
        autoIntervalMs = intervalMs;
      }
      scheduleNextAuto();
    }

    function setCaptionsEnabled(flag) {
      captionsEnabled = Boolean(flag);
    }

    function registerAvatar(planetId, hooks) {
      if (!planetId || !hooks) return;
      participants.set(String(planetId), hooks);
    }

    function unregisterAvatar(planetId) {
      participants.delete(String(planetId));
      activeLocks.delete(String(planetId));
    }

    function getState() {
      return {
        autoRandom: autoRandom,
        captionsEnabled: captionsEnabled,
        registeredCount: participants.size,
        activeCount: activeLocks.size,
        lastEventId: lastEventId,
      };
    }

    function stopAll() {
      stopCalloutLoop();
      unbindViewportSync();
      activeCallouts.clear();
      realTimers.forEach(function (id) {
        clearTimeout(id);
      });
      realTimers.clear();
      virtualQueue = [];
      activeLocks.forEach(function (lock, planetId) {
        const svg = getSvgEl(planetId);
        if (svg) {
          removeAttr(svg, 'data-impact');
          removeAttr(svg, 'data-moon-mood-lock');
          removeAttr(svg, 'data-hidden-moons');
        }
        restoreTempRing(planetId, lock);
        const p = participants.get(planetId);
        if (p && typeof p.restoreExpression === 'function') p.restoreExpression();
      });
      activeLocks.clear();
      if (stageEl) stageEl.innerHTML = '';
      if (motionCtrl && typeof motionCtrl.clearFocusPoint === 'function') {
        motionCtrl.clearFocusPoint();
      }
    }

    function destroy() {
      destroyed = true;
      autoRandom = false;
      stopCalloutLoop();
      unbindViewportSync();
      activeCallouts.clear();
      if (autoHandle) cancelTimer(autoHandle);
      autoHandle = null;
      realTimers.forEach(function (id) {
        clearTimeout(id);
      });
      realTimers.clear();
      virtualQueue = [];
      activeLocks.forEach(function (lock, planetId) {
        const svg = getSvgEl(planetId);
        if (svg) {
          removeAttr(svg, 'data-impact');
          removeAttr(svg, 'data-moon-mood-lock');
          removeAttr(svg, 'data-hidden-moons');
        }
        restoreTempRing(planetId, lock);
      });
      activeLocks.clear();
      participants.clear();
      if (stageEl && stageEl.parentNode) {
        stageEl.parentNode.removeChild(stageEl);
      }
      stageEl = null;
      if (motionCtrl && typeof motionCtrl.clearFocusPoint === 'function') {
        motionCtrl.clearFocusPoint();
      }
    }

    return {
      registerAvatar: registerAvatar,
      unregisterAvatar: unregisterAvatar,
      interruptParticipant: interruptParticipant,
      stopAll: stopAll,
      triggerA2APingPong: triggerA2APingPong,
      trigger: trigger,
      triggerRandom: triggerRandom,
      setAutoRandom: setAutoRandom,
      setCaptionsEnabled: setCaptionsEnabled,
      advance: advance,
      getState: getState,
      destroy: destroy,
    };
  }

  return {
    INTERACTION_CATALOG: INTERACTION_CATALOG,
    INTERACTION_IDS: INTERACTION_IDS,
    PROJECTILE_SVGS: PROJECTILE_SVGS,
    createDirector: createDirector,
  };
});

})(typeof globalThis !== 'undefined' ? globalThis : window, undefined, undefined);
