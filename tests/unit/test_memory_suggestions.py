import unittest
from threading import Event
from mizansen.memory_suggestions import suggest_memories

def item(uid, *, date="2025-06-18", label="scenery", reviewed=True,
         state="active", archive=1):
    return {"uid":uid,"state":state,"reviewed":reviewed,"thumbnail":uid+".jpg",
        "labels":[label],"payload":{"archive_id":archive,"date":date,"kind":"local"}}

class MemorySuggestionTests(unittest.TestCase):
    def test_groups_only_same_archive_day_and_label(self):
        rows=[item("a"),item("b"),item("c",archive=2),item("d",date="2025-06-19")]
        result=suggest_memories(rows)
        self.assertEqual(len(result),1)
        self.assertEqual(result[0]["uids"],["a","b"])
        self.assertEqual(result[0]["status"],"suggestion")

    def test_unknown_or_unapproved_people_are_not_inferred(self):
        rows=[item("a",label="family",reviewed=False),
              item("b",label="family",reviewed=False),
              item("c",label="review"),item("d",label="review")]
        self.assertEqual(suggest_memories(rows),[])

    def test_approved_people_may_group(self):
        rows=[item("a",label="family"),item("b",label="family")]
        self.assertEqual(suggest_memories(rows)[0]["label"],"family")

    def test_missing_or_invalid_dates_rejected(self):
        rows=[item("a",date=""),item("b",date="2025-99-99")]
        self.assertEqual(suggest_memories(rows),[])

    def test_cancel_and_no_mutation(self):
        rows=[item("a"),item("b")]
        before=[dict(row) for row in rows]
        flag=Event();flag.set()
        self.assertEqual(suggest_memories(rows,cancelled=flag),[])
        self.assertEqual(rows,before)

    def test_filters_inactive(self):
        self.assertEqual(suggest_memories([item("a"),item("b",state="trashed")]),[])

    def test_minimum_validation(self):
        with self.assertRaises(ValueError):
            suggest_memories([],minimum=1)

if __name__=="__main__":
    unittest.main()
