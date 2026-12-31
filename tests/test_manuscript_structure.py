import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"thesis-review"/"scripts"))
from manuscript import counts
from rule_search import plan
from pdfinput import blocks


class Chinese(unittest.TestCase):
    def test_keywords(self):
        result=counts([dict(role="abstract",text="样本 A 12.5"),dict(role="abstract",text="主题词：样本")])
        self.assertEqual(result,dict(han=2,latin=1,numbers=1,compact=7))

    def test_caption(self):
        for text,kind in [("图 3.2 所示，观察值接近。","body"),("图 3.2 总体分布","figure"),("表2.1 描述统计","table")]:
            rows=[]
            blocks([dict(text=text,size=10,bold=False,box=[20,200,300,215])],1,rows,"body",12)
            self.assertEqual(rows[0]["role"],kind)

    def test_domain(self):
        data=plan("school.edu","示例学校","人文学院","硕士",2025,"盲审",
                  [dict(title="规范",url="https://"+d) for d in ("grad.school.edu","school.edu.example.org")])
        self.assertEqual(len(data["candidates"]),1)
        self.assertIn("2025",data["candidates"][0]["missing"])

    def test_summary_lists(self):
        for role, line in [('abstract','1. 比较各地区的读者反馈。'),('english','2. Compare the two samples.')]:
            rows=[]
            zone=blocks([dict(text=line,size=12,bold=False,box=[20,200,300,215])],2,rows,role,12)
            self.assertEqual((zone,rows[0]['role']),(role,role))

    def test_exit_summary(self):
        rows=[]
        blocks([dict(text='1. Introduction',size=16,bold=True,box=[20,120,350,140])],3,rows,'english',12)
        self.assertEqual(rows[0]['role'],'h1')

    def test_dense_references(self):
        from pdfinput import body_font
        def page(size,n):
            return [dict(size=size,box=[20,100,300,115],bold=False,text='样文'*20)]*n
        self.assertEqual(body_font([page(12,9),page(12,10),page(10,38)],10),12)

    def test_summary_bounds(self):
        from pdfinput import align_summary
        rows=[dict(text=t,role=r,page=i+1) for i,(t,r) in enumerate([
            ("Abstract","title"),("2. A comparison","h1"),("Key words: examples","body"),
            ("1 Introduction","h1")])]
        align_summary(rows)
        self.assertEqual([x["role"] for x in rows],["title","english","english","h1"])
