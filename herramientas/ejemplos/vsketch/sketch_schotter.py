"""vsketch: homenaje a "Schotter" (Georg Nees, 1968): cuadrados cada vez más desordenados."""
import vsketch


class SchotterSketch(vsketch.SketchClass):
    rows = vsketch.Param(22)
    cols = vsketch.Param(12)
    fuzz = vsketch.Param(1.0)

    def draw(self, vsk: vsketch.Vsketch) -> None:
        vsk.size("a4", landscape=False)
        vsk.scale("cm")
        vsk.randomSeed(3)
        for j in range(self.rows):
            with vsk.pushMatrix():
                for i in range(self.cols):
                    with vsk.pushMatrix():
                        k = j / self.rows * self.fuzz
                        vsk.rotate(k * vsk.random(-0.8, 0.8))
                        vsk.translate(k * vsk.random(-0.3, 0.3), k * vsk.random(-0.3, 0.3))
                        vsk.rect(0, 0, 1, 1)
                    vsk.translate(1, 0)
            vsk.translate(0, 1)

    def finalize(self, vsk: vsketch.Vsketch) -> None:
        vsk.vpype("linemerge linesimplify reloop linesort")


if __name__ == "__main__":
    SchotterSketch.display()
