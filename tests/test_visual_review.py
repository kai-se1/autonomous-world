import json, os, tempfile, unittest
from pathlib import Path
os.environ['SDL_VIDEODRIVER']='dummy'
os.environ['SDL_AUDIODRIVER']='dummy'
from autonomous_world.ui import ObserverApp
from autonomous_world.construction import new_world
from autonomous_world.simulation import Simulation
from autonomous_world.viewstate import scene_focus
from autonomous_world.world_renderer import terrain_variant, WorldRenderer

class VisualReviewTests(unittest.TestCase):
    def test_extreme_saved_zoom_starts_at_observation_scale(self):
        for zoom in (16,96):
            with tempfile.TemporaryDirectory() as root:
                path=Path(root)/'display.json'
                path.write_text(json.dumps({'framing':{'version':4,'detail_zoom':zoom}}))
                w=new_world();before=w.state()
                app=ObserverApp(w,settings_path=path)
                try:
                    self.assertTrue(20<=app.viewport.width/app.camera.zoom<=25)
                    self.assertEqual(app.camera.zoom,44)
                    app.render();self.assertEqual(before,w.state())
                finally:app.close()

    def test_neighborhood_contains_houses_and_residents(self):
        w=new_world();Simulation(w).step(300)
        with tempfile.TemporaryDirectory() as root:
            app=ObserverApp(w,settings_path=Path(root)/'display.json')
            try:
                app.render()
                self.assertGreater(len(app.renderer.hitboxes),0)
                self.assertGreater(len(app.renderer.building_boxes),0)
                self.assertEqual((app.camera.x,app.camera.y),scene_focus(w))
                shore=dict(app.renderer.shore)
                self.assertEqual(shore,WorldRenderer(w).shore)
            finally:app.close()

    def test_ground_decoration_is_sparse(self):
        variants=[terrain_variant(x,y,42) for y in range(128) for x in range(128)]
        self.assertLess(sum(v>=3 for v in variants)/len(variants),.04)
        self.assertEqual(set(variants),set(range(6)))
