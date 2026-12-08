; benchmark generated from python API
(set-info :status unknown)
(declare-fun gain () Int)
(assert
 (>= gain 1))
(assert
 (<= gain 1000))
(assert
 (let ((?x37 (* 16 gain)))
 (= ?x37 4)))
(assert
 (let ((?x42 (* 19 gain)))
 (= ?x42 3)))
(assert
 (or (and (distinct (* 16 gain) 4) true) (and (distinct (* 19 gain) 3) true) (and (distinct (* 27 gain) 5) true)))
(check-sat)
