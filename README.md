# office-3d-test

An apartment that becomes an office: a 3D model, made in Blender from a measured plan with Python only. From the same sizes come the pictures, a walk through the rooms, a PDF plan and a page that shows all of it.

The page: https://office-test.demo.thilo-ai.com

## The model

Everything is in `office/`. `sizes.py` has all sizes, in centimetres, and everything else is made from it. There are no downloaded models and no downloaded textures.

You need [Blender](https://www.blender.org) 5.1. The pictures are calculated on the graphics chip of a Mac.

```bash
alias blender=/Applications/Blender.app/Contents/MacOS/Blender

blender -b --factory-startup -P office/check.py                        # does everything fit, do the doors open
blender -b --factory-startup -P office/drawings.py                     # drawings/office.pdf
blender -b --factory-startup -P office/pictures.py -- out 2560 512     # the pictures of the rooms
blender -b --factory-startup -P office/walk.py -- out 1920 64          # the walk, one picture after another
```

The logo on the wall is read from a file that is not in this repository. Without it the wall stays white.

## The page

`site/` is a page with React, Vite and TypeScript. Node.js 26 is enough to work on it, Blender is only needed to make the model again.

```bash
cd site
npm install
npm run dev      # local dev server
npm run build    # type-check and build to dist/
npm start        # build and serve it, on the port in PORT or on 4173
npm run model    # make the 3D model for the page again, from office/
npm run media    # make the small pictures again; with -- film.mp4 also the walk
```

`office/web.py` builds the same office with fewer edges. It calculates the daylight once with Cycles and saves it in two pictures that lie over the model, so a phone has very little to calculate. The model with its light is about 2.5 MB. The walk has no sound and is there twice: in full HD, and smaller for phones.

## Deploy

`.github/workflows/deploy.yml` builds the page on every pull request. When `main` changes it also copies it to https://office-test.demo.thilo-ai.com. This needs three repository secrets: `DEPLOY_JUMP_KEY`, `DEPLOY_KEY` and `DEPLOY_KNOWN_HOSTS`. `DEPLOY_KEY` must be a key limited to the folder of this site, because the deploy deletes everything there that is not in the build.

## Credits

Idea and direction: Igor Jeremić ([@ijdigital](https://github.com/ijdigital) on GitHub). Built with [Thilo-AI](https://thilo-ai.com).

The code of this site is open source: [github.com/thilo-ai/office-3d-test](https://github.com/thilo-ai/office-3d-test)

## License

MIT, see [LICENSE](LICENSE). The typeface on the page is [Familjen Grotesk](https://github.com/Familjen-Sthlm/Familjen-Grotesk), under the SIL Open Font License.
