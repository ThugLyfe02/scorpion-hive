import {build} from "esbuild";
import {mkdir,copyFile} from "node:fs/promises";
await mkdir("dist",{recursive:true});
await build({entryPoints:["src/main.js"],bundle:true,format:"esm",target:["es2022"],outfile:"dist/app.js",minify:true,legalComments:"linked"});
await copyFile("index.html","dist/index.html");
await copyFile("src/style.css","dist/style.css");
