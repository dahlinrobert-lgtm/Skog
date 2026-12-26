import unittest
from scripts.sentinel_drizzle_synthetic import (
    LIMITED_OFFSETS,DIVERSE_OFFSETS,footprint,aggregate,model_row,dot,rank_proxy,project,fit,truth_map,
    observe,reconstruct,mse
)


class DrizzleSyntheticTests(unittest.TestCase):
    def test_exact_box_overlap(self):
        self.assertAlmostEqual(sum(footprint(0,0)),1)
        self.assertAlmostEqual(sum(footprint(2,0)),.5)
        self.assertAlmostEqual(sum(footprint(2,2)),.25)
        self.assertTrue(all(v>=0 for v in footprint(.25,-.25,True)))
        self.assertLessEqual(sum(footprint(.25,-.25,True)),1)

    def test_coarse_model_preserves_constant_field(self):
        row=footprint(1.25,-.5,True)
        values=(.1,.2,.3,.4)
        fine=tuple(values[(x//2)*2+y//2] for x in range(4) for y in range(4))
        self.assertAlmostEqual(dot(row,fine),dot(model_row(row,2),values))

    def test_mass_projection(self):
        for total in (0,.25,2.4,4):
            x=project((-2.,.1,.9,3.),total)
            self.assertAlmostEqual(sum(x),total,places=10)
            self.assertTrue(all(0<=v<=1 for v in x))

    def test_repeated_rank_deficient_and_ambiguous(self):
        r=footprint(0,0)
        a=truth_map("cluster",.25,1601)
        b=truth_map("checker",.25,1601)
        self.assertNotEqual(a,b)
        self.assertEqual(dot(r,a),dot(r,b))
        self.assertEqual(rank_proxy([r]*26,16)[0],1)
        x,reason,_=reconstruct(.25,((r,.25),)*25,True,4)
        self.assertEqual((x,reason),((.25,)*16,"rank"))

    def test_different_footprints_full_rank(self):
        rows=[footprint(*s) for s in DIVERSE_OFFSETS]
        self.assertEqual(rank_proxy(rows,16)[0],16)
        self.assertEqual(rank_proxy([model_row(r,2) for r in rows],4)[0],4)

    def test_limited_offsets_leave_middle_cells_ambiguous(self):
        rows=[footprint(*s) for s in LIMITED_OFFSETS]
        self.assertEqual(rank_proxy(rows,16)[0],9)
        a=[0.]*16; b=[0.]*16
        a[5]=1.; b[9]=1.
        self.assertNotEqual(a,b)
        self.assertEqual([dot(r,a) for r in rows],[dot(r,b) for r in rows])

    def test_clean_shifted_improves_simple_case(self):
        t=truth_map("cluster",.25,1601)
        a,s,stable=observe(t,"clean",0,"none",1601,"diverse")
        x,reason,_=reconstruct(a,s,stable,4)
        self.assertEqual(reason,"detail_model")
        self.assertLess(mse(x,t),mse((a,)*16,t))
        self.assertAlmostEqual(sum(x)/16,a,places=9)

    def test_anchor_noisy_but_conserved(self):
        t=truth_map("diffuse",.5,1601)
        a,s,stable=observe(t,"blur_known",.01,"none",1601,"diverse")
        x,_,_=reconstruct(a,s,stable,2)
        self.assertAlmostEqual(sum(x)/4,a,places=9)
        self.assertNotEqual(a,sum(t)/16)

    def test_mask_and_no_anchor(self):
        t=truth_map("diffuse",.5,1601)
        a,s,stable=observe(t,"clean",0,"sparse",1601,"diverse")
        self.assertEqual(sum(v is not None for _,v in s),4)
        self.assertEqual(reconstruct(a,s,stable,4)[1],"rank")
        self.assertEqual(reconstruct(None,s,stable,4),(None,"no_anchor",None))

    def test_declared_unstable(self):
        t=truth_map("cluster",.5,1601)
        a,s,stable=observe(t,"declared_unstable",0,"none",1601,"diverse")
        self.assertEqual(reconstruct(a,s,stable,4),((a,)*16,"unstable",None))

    def test_wrong_halo_not_encoded_as_more_rank(self):
        t=truth_map("cluster",.5,1601)
        a,s,_=observe(t,"clean",0,"none",1601,"diverse")
        b,v,_=observe(t,"halo_hidden",0,"none",1601,"diverse")
        self.assertEqual(a,b)
        self.assertEqual(tuple(r for r,_ in s),tuple(r for r,_ in v))
        self.assertNotEqual(tuple(y for _,y in s),tuple(y for _,y in v))

    def test_same_anchor_and_noise_draws(self):
        t=truth_map("cluster",.25,1601)
        a,s,_=observe(t,"clean",.01,"none",1601,"diverse")
        b,v,_=observe(t,"clean",.01,"none",1601,"repeated")
        self.assertEqual(a,b)
        self.assertEqual(len(s),len(v))
        # Central pointing appears in both schedules with same noise.
        self.assertEqual(s[12],v[12])


if __name__=="__main__":
    unittest.main()
