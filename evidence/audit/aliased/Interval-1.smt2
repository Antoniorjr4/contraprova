; benchmark generated from python API
(set-info :status unknown)
(declare-fun gain () Int)
(assert
 (>= gain 1))
(assert
 (<= gain 1000))
(assert
 (let ((?x32 (* 16 gain)))
 (= ?x32 4)))
(assert
 (let ((?x11 (* 21 gain)))
 (= ?x11 5)))
(assert
 (or (and (distinct (* 16 gain) 4) true) (and (distinct (* 21 gain) 5) true) (and (distinct (* 27 gain) 9) true)))
(check-sat)
