import {defineConfig} from "vite";
import {resolve} from "node:path";
export default defineConfig({publicDir:false,build:{outDir:"dist-student",rollupOptions:{input:resolve(process.cwd(),"student.html")}}});
