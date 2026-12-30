import unittest
from threading import Event
from mizansen.face_sample_audit import audit_face_samples


def sample(person, vector, archive=1, role="family"):
    return dict(archive=str(archive), person=person, role=role, vector=vector)


class FaceSampleAuditTests(unittest.TestCase):
    def test_other_archives_never_influence_audit(self):
        data=[sample("Anne",[1,0]),sample("Baba",[0,1],archive=2)]
        result=audit_face_samples(data,archive=1)
        self.assertEqual(result["people"],1)
        self.assertEqual(result["samples"],1)
        self.assertFalse(result["warnings"])

    def test_different_people_same_vector_is_review_only(self):
        data=[sample("Anne",[1,0]),sample("Baba",[0.99,0.01])]
        before=[dict(row) for row in data]
        result=audit_face_samples(data,archive=1)
        self.assertEqual(result["warnings"][0]["issue"],"possible_cross_person_conflict")
        self.assertEqual(data,before)

    def test_inconsistent_samples_within_person(self):
        data=[sample("Anne",[1,0]),sample("Anne",[0,1])]
        result=audit_face_samples(data,archive=1)
        self.assertEqual(result["warnings"][0]["issue"],"inconsistent_same_person")

    def test_consistent_samples_without_warning(self):
        data=[sample("Anne",[1,0]),sample("Anne",[0.98,0.02])]
        self.assertEqual(audit_face_samples(data,archive=1)["warnings"],[])

    def test_invalid_vector_reported_not_exposed(self):
        data=[sample("Anne","not-json"),sample("Baba",[float("nan"),0])]
        result=audit_face_samples(data,archive=1)
        self.assertEqual(result["invalid_samples"],2)
        self.assertEqual(result["samples"],0)
        self.assertEqual(result["warnings"],[])

    def test_cancel_prevents_processing(self):
        stop=Event();stop.set()
        result=audit_face_samples([sample("Anne",[1,0])],archive=1,cancelled=stop)
        self.assertTrue(result["cancelled"])
        self.assertEqual(result["samples"],0)

    def test_archive_and_limit_required(self):
        with self.assertRaises(ValueError):
            audit_face_samples([],archive=None)
        with self.assertRaises(ValueError):
            audit_face_samples([],archive=1,max_warnings=0)


if __name__=="__main__":
    unittest.main()
